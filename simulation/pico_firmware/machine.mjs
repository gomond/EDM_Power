// Runs the real decision code (edm_logic.h, compiled to logic.wasm) and the real assembled pulse program against a simulated machine.
// Used by pico_firmware_check.mjs and arduino_link/link_check.mjs. First two arguments: logic.wasm edm_pulse.pio.h
import fs from 'fs';
const wasm = new WebAssembly.Module(fs.readFileSync(process.argv[2]));
const txt = fs.readFileSync(process.argv[3], 'utf8');
const prog = [...txt.split('edm_pulse_program_instructions')[1].split('};')[0].matchAll(/0x([0-9a-f]{4}),/g)].map(m => parseInt(m[1], 16));
export const CY = 125, NEVER = 0xFFFFFFFF;
export const crc = s => { let c = 0; for (const h of Buffer.from(s)) { c ^= h; for (let i = 0; i < 8; i++) c = c & 1 ? (c >> 1) ^ 0xA001 : c >> 1; } return c; };
export const S = { LOCKED: 0, RESETTING: 1, READY: 2, PROBE: 3, RUN: 4, PAUSE: 5 };
export const F = ['NONE', 'POWER_UP', 'WATCHDOG', 'CLOCK', 'TRIP', 'READY_LOST', 'NO_READY', 'CHANNEL', 'HOT', 'NTC_OPEN', 'SUPPLY', 'STATUS', 'ADC', 'PULSE_ENGINE'];
export const STOP = ['NONE', 'CMD', 'SPARK_EN', 'LINK', 'SHORT', 'FAULT'];

export class Machine {
  constructor(o = {}) {
    this.f = new WebAssembly.Instance(wasm).exports; this.seed = o.seed || 1; this.base = o.base || 1000; this.t = 0;       // cycles
    this.pc = 0; this.x = 0; this.y = 0; this.osr = 0; this.isr = 0; this.fifo = []; this.res = []; this.pins = 0xFF; this.side = 2; this.busy = 0;
    this.gap = 'spark'; this.trip = 1; this.ready = 0; this.spark = 1; this.faults = 0; this.temp = 1650; this.vsys = 5000; this.adcOn = 1; this.srOn = 1; this.linkOn = 1; this.srBad = 0; this.canReady = 1; this.canReset = 1; this.shortBit = 1;
    this.nextLoop = 0; this.nextSr = 0; this.nextAdc = 0; this.nextHb = 0; this.loopUs = o.loopUs || 5; this.hang = false; this.engineStuck = false;
    this.lines = []; this.cur = ''; this.id = 0; this.armed = 0; this.ignAt = 0; this.fireAt = Infinity; this.maxLoop = 0;
    this.pulses = []; this.p = null; this.rstSeen = 0; this.rstAt = -1; this.shortSeen = 0; this.bad = [];
    this.f.init(this.now(), o.fault ?? 1);
  }
  now() { return (this.base + Math.floor(this.t / CY)) >>> 0; }
  rnd() { this.seed = (Math.imul(this.seed, 1103515245) + 12345) >>> 0; return this.seed / 4294967296; }
  send(body, breakCrc) { const l = body + ',' + (crc(body) ^ (breakCrc ? 1 : 0)).toString(16).toUpperCase().padStart(4, '0') + '\n'; for (const c of Buffer.from(l)) this.f.rx(c, this.now()); }
  cmd(op, ...a) { this.send(['CMD', ++this.id, op, ...a].join(',')); this.f.tick; let r = ''; this.drain(); return this.lines.filter(l => l.startsWith('ACK,' + this.id + ',') || l.startsWith('ERR,' + this.id + ',') || l.startsWith('RSP,' + this.id + ',')).pop() || 'no reply'; }
  drain() { for (let c; (c = this.f.tx()) >= 0;) { if (c === 10) { const k = this.cur.lastIndexOf(','); if (parseInt(this.cur.slice(k + 1), 16) !== crc(this.cur.slice(0, k))) this.bad.push('bad CRC sent: ' + this.cur); this.lines.push(this.cur); this.cur = ''; } else this.cur += String.fromCharCode(c); } }
  get st() { return this.f.state(); } get fault() { return F[this.f.fault()]; } get stop() { return STOP[this.f.stopr()]; }
  // real outputs after the hardware gate: both ARM_N and SPARK_EN must allow it
  gate() { return this.armed && this.spark; }
  gapLow() { if (this.gap === 'short') return 1; if (!(this.side & 1)) return 1; const u = this.t - this.ignAt; return u < CY || this.t >= this.fireAt ? 1 : 0; }
  setSide(s) {
    const was = this.side; this.side = s;
    if ((s & 1) && !(was & 1)) { if (this.lastIgn !== undefined) { const d = (this.t - this.lastIgn) / CY; if (d < this.minCycle || this.minCycle === undefined) this.minCycle = d; } this.lastIgn = this.ignAt = this.t; this.fireAt = this.gap === 'open' ? Infinity : this.t + (3 + this.rnd() * (this.delay || 30)) * CY; }
    if (this.p) { if (!(s & 2) && this.p.h0 === undefined) this.p.h0 = this.t; if ((s & 2) && this.p.h0 !== undefined && this.p.h1 === undefined) this.p.h1 = this.t; }
  }
  setPins(v) {
    if (v === this.pins) return; const t = this.t;
    if (this.p && v === 0xFF) { this.p.off = t; if (this.gate()) this.pulses.push(this.p); this.p = null; }
    else if (v !== 0xFF) { this.p = { on: t, mask: v }; if (!this.gate()) this.p.dead = 1; }
    this.pins = v;
  }
  pioStep() {        // one instruction of the assembled program
    const w = prog[this.pc], op = w >> 13, side = (w >> 11) & 3, dly = (w >> 8) & 7, a = (w >> 5) & 7, n = w & 31;
    if (side !== this.side) this.setSide(side);
    let nx = this.pc === 21 ? 0 : this.pc + 1;
    if (op === 0) { let j = a === 0 ? 1 : a === 1 ? !this.x : a === 2 ? this.x-- !== 0 : a === 4 ? this.y-- !== 0 : a === 6 ? this.gapLow() : (() => { throw 'jmp'; })(); this.x >>>= 0; this.y >>>= 0; if (j) nx = n; }
    else if (op === 3) { const c = n || 32, v = c === 32 ? this.osr : this.osr & ((1 << c) - 1); this.osr = c === 32 ? 0 : this.osr >>> c; if (a === 0) this.setPins(v & 255); else if (a === 1) this.x = v; else if (a === 2) this.y = v; else if (a !== 3) throw 'out'; }
    else if (op === 4 && (w & 0x80)) { if (!this.fifo.length) { this.starved = this.pc === 10 ? 1 : this.starved; this.busy = this.nextLoop; return; } this.osr = this.fifo.shift(); }
    else if (op === 4) { if (this.res.length < 4) this.res.push(this.isr >>> 0); else this.lost = 1; }
    else if (op === 5) { const src = n & 7, inv = (n >> 3) & 3; let v = src === 3 ? 0 : src === 2 ? this.y : null; if (inv === 1) v = ~v >>> 0; if (a === 0) this.setPins(v & 255); else if (a === 6) this.isr = v; else if (a !== 2) throw 'mov'; }
    else if (op === 7) this.x = n; else throw 'op' + op;
    this.pc = nx; this.busy = this.t + (1 + dly) * CY / 125;
  }
  pioReset() { if (this.side & 1) this.setSide(2); this.side = 2; this.setPins(0xFF); this.fifo = []; this.res = []; this.pc = 0; this.busy = this.t; }
  sr() { const sh = this.shortBit && this.gate() && this.gap === 'short' && this.pins !== 0xFF && this.t - this.p.on > 2 * CY; return this.faults | (this.ready ? 0x100 : 0) | (sh ? 0x200 : 0) | (this.trip ? 0x400 : 0) | (this.srBad ? 0x8000 : 0); }
  loop() {
    const now = this.now();
    if (this.linkOn && this.t >= this.nextHb) { this.send('HB,1'); this.nextHb = this.t + 100000 * CY; }
    const sn = this.srOn && this.t >= this.nextSr - 0 ? 1 : 0, an = this.adcOn && this.t >= this.nextAdc ? 1 : 0;
    let sr = this.sr() | this.shortSeen; if (sn) { this.nextSr = this.t + 16 * CY; this.shortSeen = 0; } if (an) this.nextAdc = this.t + 20000 * CY;
    this.f.tick(now, this.spark, this.trip, sn, sr, an, 800, 200, this.temp, this.vsys);
    if (!this.f.arm() && this.armed) { this.armed = 0; this.pioReset(); } else if (this.f.arm() && !this.armed) { this.pioReset(); this.armed = 1; }
    if (this.f.rst()) { if (this.rstAt < 0) { this.rstSeen++; this.rstAt = this.t; } if (this.canReset && this.t - this.rstAt > 10000 * CY) this.trip = 0; } else this.rstAt = -1;
    if (this.trip) { this.ready = 0; this.readyAt = this.t + 300000 * CY; } else if (this.canReady && !this.ready && this.t >= this.readyAt) this.ready = 1;
    if (this.armed) { for (let k = 0; k < 4 && this.res.length; k++) this.f.result(now, this.res.shift()); if (this.f.next(now)) { if (this.fifo.length > 2) this.bad.push('FIFO overfull'); this.fifo.push(this.f.w0() >>> 0, this.f.w1() >>> 0); } }
    this.drain(); this.nextLoop = this.t + Math.round((this.loopUs * (0.6 + 0.8 * this.rnd())) * CY);
    if (this.stopNote === undefined && this.watch && !this.gateOn()) this.stopNote = this.t;
  }
  gateOn() { return this.gate() && (this.pins !== 0xFF || (this.side & 1)); }
  run(us, until) {
    const end = this.t + us * CY;
    while (this.t < end) {
      if (!this.hang && this.t >= this.nextLoop) { this.loop(); if (until && until()) return true; }
      if (this.gateOn()) this.lastOn = this.t;
      if (this.t >= this.busy && !this.engineStuck) this.pioStep();
      if (this.gap === 'short' && this.sr() & 0x200) this.shortSeen = 0x200;
      const a = this.hang ? Infinity : this.nextLoop, b = this.engineStuck ? Infinity : (this.busy > this.t ? this.busy : this.t + 1); this.t = Math.min(a > this.t ? a : this.t + 1, b, end);
    }
    return until ? until() : true;
  }
  boot(set = [50, 100, 50, 4, 200]) { this.run(600000); const a = this.cmd('RESET'); this.run(500000); const b = this.cmd('SET', ...set); return a.endsWith(',' + a.split(',').pop()) && this.st === S.READY && b.includes(',OK,'); }
  start() { const r = this.cmd('START'); this.run(20000); return r.includes(',OK,'); }
}
