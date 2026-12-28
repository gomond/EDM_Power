// The whole patched ArduinoEDM sketch and the Pico's decision code + assembled pulse program, joined by a simulated 115200 baud cable,
// driving an electrode that moves by step pulses, sparks, erodes metal and can touch.
// Used by link_check.mjs and rig_server.mjs. First three arguments: logic.wasm edm_pulse.pio.h arduino.wasm
import fs from 'fs';
import { Machine, CY, S, F, STOP } from '../pico_firmware/machine.mjs';
const awasm = new WebAssembly.Module(fs.readFileSync(process.argv[4]));
const TICK = 1000 / 53, BYTE = 87;
export class Rig {
  constructor(o = {}) {
    const r = this; this.m = new Machine({ seed: o.seed || 3, loopUs: 8 }); this.m.linkOn = 0; this.toA = []; this.toP = []; this.aFree = 0; this.pFree = 0; this.cable = 1; this.noise = 0;
    this.m.drain = function () { for (let c; (c = this.f.tx()) >= 0;) { r.aFree = Math.max(r.aFree, this.t / CY) + BYTE; if (r.cable) r.toA.push([r.aFree, r.noise && this.rnd() < r.noise ? c ^ 4 : c]); } };
    this.a = new WebAssembly.Instance(awasm).exports; this.t0 = 5000000; this.start = o.start ?? 20000; this.a.a_init(this.t0, Math.floor(this.start / TICK)); this.a.a_pin(8, 0); this.a.a_pin(9, 0);
    this.work = this.start - (o.gap ?? 100); this.contact = 0; this.spark = o.spark ?? 0.004; this.lines = []; this.cur = ''; this.panel = 1; this.nextHb = 0; this.id = 0; this.pn = 0; this.pass = o.pass || 60; this.minGap = 1e9; this.frozen = 0; this.dirt = 0; this.log = []; this.usb = [];
    this.type('P1\n'); this.wait(5000);
  }
  type(s) { this.usb.push(s); }
  get us() { return this.m.t / CY; } get pos() { return this.start + this.a.a_steps() * 2.5; } get gap() { return this.pos - this.work; }
  step() {
    const m = this.m, g = this.gap; this.minGap = Math.min(this.minGap, g);
    m.gap = g <= 0 || this.dirt ? 'short' : 'spark'; m.delay = Math.min(1e6, 3 * Math.exp((g - 10) / 8)); m.spark = this.a.a_get(12);
    m.run(this.pass);
    if (!this.noErode) this.work -= (m.pulses.length - this.pn) * this.spark * (g > 0 ? 1 : 0); this.pn = m.pulses.length;
    const u = this.us;
    while (this.toA.length && this.toA[0][0] <= u) this.a.a_ser(this.toA.shift()[1]);
    while (this.toP.length && this.toP[0][0] <= u) m.f.rx(this.toP.shift()[1], m.now());
    if (this.panel && u >= this.nextHb) { this.type('HB,1\n'); this.nextHb = u + 500000; }
    if (this.usb.length && !this.frozen) for (const c of Buffer.from(this.usb.shift())) this.a.a_usb(c);      // one line at a time
    if (this.frozen) return;
    this.a.a_enc(Math.floor(this.pos / TICK)); this.a.a_pin(17, this.cable ? m.f.feed() : 0);
    this.a.a_loop(this.t0 + Math.floor(u)); for (let c; (c = this.a.a_sertx()) >= 0;) { this.pFree = Math.max(this.pFree, u) + BYTE; if (this.cable) this.toP.push([this.pFree, this.noise && m.rnd() < this.noise ? c ^ 2 : c]); }
    for (let c; (c = this.a.a_usbtx()) >= 0;) if (c === 10) { this.lines.push(this.cur.trim()); this.cur = ''; } else this.cur += String.fromCharCode(c);
  }
  wait(us, until) { const e = this.us + us; while (this.us < e) { this.step(); if (until && until()) return true; } return !until; }
  cmd(op, ...a) { const id = ++this.id; this.type(['CMD', id, op, ...a].join(',') + '\n'); this.wait(20000, () => this.reply(id)); return this.reply(id) || 'no reply'; }
  reply(id) { return this.lines.find(l => /^(ACK|ERR|RSP),/.test(l) && l.split(',')[1] === '' + id); }
  psu() { const l = this.lines.filter(l => l.startsWith('PSU,')).pop(); return l ? l.split(',') : []; }
  get cut() { return this.a.a_get(12); } evt(s) { return this.lines.filter(l => l.startsWith('EVT') && l.includes(s)); }
  up(set = [20, 40, 50, 4, 200]) { this.wait(700000); const r = this.cmd('PSU_RESET'); this.wait(1500000, () => this.m.st === S.READY); this.wait(150000); const s = this.cmd('PSU_SET', ...set); this.wait(30000); return r.startsWith('ACK') && s.startsWith('ACK') && this.m.st === S.READY; }
  go() { const r = this.cmd('PSU_CUT', 1); this.wait(400000, () => this.m.st === S.RUN); this.wait(150000); return r.startsWith('ACK') && this.m.st === S.RUN; }
}
