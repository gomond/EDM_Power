// Tests of the Pico decision code. Usage: node pico_firmware_check.mjs logic.wasm edm_pulse.pio.h [test name]
import { Machine, CY, S, F, STOP } from './machine.mjs';
let fails = 0, only = process.argv[4];
const check = (name, ok, info = '') => { if (!ok) fails++; console.log((ok ? 'ok   ' : 'FAIL ') + name + (info ? '  [' + info + ']' : '')); };
const test = (n, f) => { if (only && !n.includes(only)) return; try { f(n); } catch (e) { check(n, false, 'crash: ' + (e.stack || e)); } };
const us = c => (c / CY).toFixed(1);
function pulseFacts(m) {
  let duty = 0, onMax = 0, onMin = 1e9, holdBad = 0, chans = new Set();
  for (let i = 0; i < m.pulses.length; i++) { const p = m.pulses[i], on = p.off - p.on; onMax = Math.max(onMax, on); onMin = Math.min(onMin, on); chans.add(p.mask);
    if (m.pulses[i + 1]) duty = Math.max(duty, on / (m.pulses[i + 1].on - p.on));
    if (p.h0 !== undefined && (p.h1 === undefined || p.h1 >= p.off || p.h0 - p.on < 2.7 * CY)) holdBad++; }
  return { n: m.pulses.length, duty, onMax: onMax / CY, onMin: onMin / CY, holdBad, masks: [...chans], cycle: m.minCycle };
}

test('normal run', n => { const m = new Machine(); check(n + ': boots to READY only after RESET', m.boot(), m.fault); check(n + ': starts', m.start()); m.run(300000); const p = pulseFacts(m);
  check(n + ': sparks', m.st === S.RUN && p.n > 500, `${p.n} pulses`); check(n + ': feed allowed', m.f.feed() === 1); check(n + ': 4 channels only', p.masks.join() === '240', p.masks.join());
  check(n + ': 50 us on-time', p.onMin > 49.5 && p.onMax < 50.6, `${p.onMin.toFixed(2)} to ${p.onMax.toFixed(2)}`); check(n + ': no bad lines, no lost results', !m.bad.length && !m.lost && !m.starved, m.bad[0]); check(n + ': RESET line pulled once', m.rstSeen === 1);
  const s = m.lines.filter(l => l.startsWith('STAT')).pop(); check(n + ': STAT says spark', s.includes(',RUN,SPARK,NONE,'), s); });
test('settings sweep', n => { let worst = { duty: 0, onMax: 0, cycle: 1e9, hold: 0, runs: 0 }, bad = [];
  for (const on of [2, 5, 7, 10, 20, 100, 500, 2000]) for (const off of [2, 20, 500, 5000]) for (const ch of [1, 2, 8]) { const m = new Machine({ seed: on * 7 + off + ch }); if (!m.boot([on, off, 50, ch, 100]) || !m.start()) { bad.push('no start ' + [on, off, ch]); continue; }
    m.run(Math.max(12000, (on + off) * 45)); const p = pulseFacts(m); if (m.st !== S.RUN || p.n < 8) bad.push(`${[on, off, ch]} st${m.st} n${p.n} ${m.fault}`); worst.runs++; worst.duty = Math.max(worst.duty, p.duty); worst.onMax = Math.max(worst.onMax, p.onMax); worst.cycle = Math.min(worst.cycle, p.cycle); worst.hold += p.holdBad; if (m.starved || m.lost || m.bad.length) bad.push('engine ' + [on, off, ch]); }
  check(n + ': all run', !bad.length, bad.slice(0, 4).join(' | ')); check(n + ': duty never over 50%', worst.duty <= 0.5, (100 * worst.duty).toFixed(1) + '%'); check(n + ': on-time never over 2 ms', worst.onMax < 2001, worst.onMax.toFixed(1) + ' us'); check(n + ': ignitions at least 20 us apart', worst.cycle >= 19.9, worst.cycle.toFixed(2) + ' us'); check(n + ': HOLD low only after settling and high before off', worst.hold === 0); });
// average current from the simulated pulses: each on-time against the time to the next pulse, and the whole run
const amps = (m, ch, dA, from = 0) => { const q = m.pulses.filter(p => p.on > from); let top = 0, sum = 0; for (let i = 0; i + 1 < q.length; i++) { const on = q[i].off - q[i].on; sum += on; top = Math.max(top, ch * dA / 10 * on / (q[i + 1].on - q[i].on)); } return { n: q.length, top, avg: ch * dA / 10 * sum / (q[q.length - 1].on - q[0].on) }; };
test('supply limit', n => { let top = 0, bad = [];
  for (const [ch, dA] of [[8, 50], [8, 45], [7, 50], [7, 47], [8, 40]]) for (const [on, off] of [[2, 2], [10, 2], [17, 5], [50, 50], [200, 200], [500, 2], [2000, 2], [2000, 2000]]) { const m = new Machine({ seed: on + off + ch }); m.delay = 0.01; if (!m.boot([on, off, dA, ch, 100]) || !m.start()) { bad.push('no start'); continue; }
    m.run(Math.max(15000, on * 60)); const a = amps(m, ch, dA); top = Math.max(top, a.top); if (a.top > 16 || a.n < 10 || m.st !== S.RUN || m.bad.length || m.lost || m.starved) bad.push([ch, dA, on, off, a.top.toFixed(2), a.n, m.st]); }
  check(n + ': never over 16 A average, teaching pulses included', !bad.length, bad.length ? bad.slice(0, 4).join(' | ') : top.toFixed(2) + ' A at most');
  const run = (set, us = 100000) => { const m = new Machine(); m.delay = 0.01; m.boot(set); m.start(); m.run(us); return m; }, off = m => { const q = m.pulses.slice(-9); return (q[8].on - q[7].off) / CY; };
  let m = run([500, 2, 50, 8, 100]), a = amps(m, 8, 50); check(n + ': 8 x 5 A still gets nearly all of it', a.avg > 15.7 && a.avg <= 16, a.avg.toFixed(2) + ' A');
  const o = [[[200, 200, 50, 6, 100], 201], [[200, 200, 40, 8, 100], 201], [[200, 400, 50, 8, 100], 400], [[200, 200, 50, 1, 100], 201]].map(([s, w]) => [off(run(s)), w]); check(n + ': settings within the limit are left alone', o.every(([g, w]) => g > w && g < w + 7), o.map(x => x[0].toFixed(1)).join(', ') + ' us off');
  m = run([500, 2, 20, 8, 100]); const t0 = m.t; m.cmd('SET', 500, 2, 50, 8, 100); m.run(100000); a = amps(m, 8, 50, t0 + 2900 * CY); check(n + ': holds after a change of current while cutting', a.top <= 16 && a.n > 40 && m.st === S.RUN, `${a.top.toFixed(2)} A, ${a.n} pulses`);
  check(n + ': GET_CFG still shows what was asked for', m.cmd('GET_CFG').includes(',1,500,2,50,8,100'), m.lines[m.lines.length - 1]); });
const stopCase = (n, act, want, limitUs) => test(n, () => { const m = new Machine(); m.boot([200, 200, 50, 8, 200]); m.start(); m.run(30000); m.run(5000, () => m.gateOn() && m.p && !m.p.dead && m.t - m.p.on > 40 * CY); const live = m.gateOn(), was = m.st, t0 = m.t; act(m); m.lastOn = t0; const end = m.t + 800000 * CY; while (m.t < end) { m.run(20); if (m.st !== S.RUN && m.st !== S.PROBE && m.st !== S.PAUSE && m.t - m.lastOn > 5000 * CY) break; }
  const d = (m.lastOn - t0) / CY; check(n, live && was === S.RUN && want(m) && d <= limitUs && m.f.feed() === 0 && !m.armed, `${m.fault}/${m.stop}, outputs off ${d.toFixed(0)} us later`); m.run(300000); check(n + ': stays off', m.st <= S.READY && !m.armed && m.rstSeen === 1); });
const locked = f => m => m.st === S.LOCKED && m.fault === f;
stopCase('TRIP', m => { m.trip = 1; }, locked('TRIP'), 40);
stopCase('SPARK_EN dropped', m => { m.spark = 0; }, m => m.st === S.READY && m.stop === 'SPARK_EN', 40);
stopCase('STOP command', m => { m.cmd('STOP'); }, m => m.st === S.READY && m.stop === 'CMD', 40);
stopCase('link lost', m => { m.linkOn = 0; }, m => m.st === S.READY && m.stop === 'LINK', 510000);
stopCase('channel fault', m => { m.faults = 4; }, m => locked('CHANNEL')(m) && m.lines.some(l => l.includes(',CHANNEL,04,')) | 1, 80);
stopCase('READY lost', m => { m.ready = 0; m.canReady = 0; }, locked('READY_LOST'), 80);
stopCase('heatsink hot', m => { m.temp = 700; }, locked('HOT'), 90000);
test('heatsink limit', n => { const mv = c => { const r = 1e4 * Math.exp(3950 * (1 / (c + 273.15) - 1 / 298.15)); return Math.round(3300 * r / (r + 7150)); };     // main board: 10k B3950 NTC, R934 = 7k15
  for (const [c, want] of [[-20, 0], [25, 0], [56, 0], [63, 0], [65.5, 1], [69, 1]]) { const m = new Machine(); m.boot([200, 200, 50, 8, 200]); m.start(); m.temp = mv(c); m.run(200000); check(`${n}: ${c} C ${want ? 'stops' : 'keeps running'}`, want ? locked('HOT')(m) : m.st === S.RUN, m.temp + ' mV ' + m.fault); } });
stopCase('NTC open', m => { m.temp = 3290; }, locked('NTC_OPEN'), 90000);
stopCase('5 V supply low', m => { m.vsys = 4000; }, locked('SUPPLY'), 90000);
stopCase('status chips stop', m => { m.srOn = 0; }, locked('STATUS'), 6000);
stopCase('status wire stuck high', m => { m.srBad = 1; }, locked('STATUS'), 80);
stopCase('ADC stops', m => { m.adcOn = 0; }, locked('ADC'), 60000);
stopCase('pulse engine stops', m => { m.engineStuck = true; }, locked('PULSE_ENGINE'), 25000);
test('code hangs', n => { const m = new Machine(); m.boot([2000, 2000, 50, 8, 500]); m.start(); m.run(20000); m.hang = true; m.fifo.length; const k = m.pulses.length, t0 = m.t; let last = 0; for (let i = 0; i < 500; i++) { m.run(100); if (m.gateOn()) last = m.t - t0; } check(n + ': pulses end by themselves before the 50 ms watchdog', last / CY < 14000 && !(m.side & 1), `last output ${us(last)} us after the hang, ${m.pulses.length - k} pulses`); });
for (const bit of [1, 0]) test('gap shorts' + (bit ? '' : ' (SHORT signal missing)'), n => { const m = new Machine(); m.boot([100, 100, 50, 8, 200]); m.start(); m.run(50000); m.shortBit = bit; m.gap = 'short'; const k = m.pulses.length, t0 = m.t; let feedOff; m.run(1000000, () => { if (!m.f.feed() && !feedOff) feedOff = m.t; return m.st === S.PAUSE; }); const c = m.pulses.length - k; check(n + ': stops pulsing', m.st === S.PAUSE && c <= (bit ? 7 : 68), `${c} pulses, ${us(m.t - t0)} us; feed stopped after ${us(feedOff - t0)} us`);
  const k2 = m.pulses.length; m.run(300000); check(n + ': at most the one queued pulse after that', m.pulses.length <= k2 + 1, `${m.pulses.length - k2}`); check(n + ': STAT says short', m.lines.filter(l => l.startsWith('STAT')).pop().includes(',SHORT,'));
  m.gap = 'spark'; m.run(60000); check(n + ': resumes when clear', m.st === S.RUN && m.f.feed() === 1); m.gap = 'short'; m.run(11000000, () => m.st === S.READY); check(n + ': gives up after 10 s', m.st === S.READY && m.stop === 'SHORT' && !m.armed, `${us(m.t - t0)} us`); });
test('brief shorts back off', n => { const m = new Machine(); m.boot([50, 60, 50, 2, 100]); m.start(); m.run(20000); let mx = 1; m.shortBit = 0; m.gap = 'short'; m.run(1000000, () => { mx = Math.max(mx, m.f.stretch()); return mx >= 4; }); m.gap = 'spark'; m.run(400000); check(n, mx >= 4 && m.f.stretch() === 1 && m.st === S.RUN, 'off-time up to x' + mx + ', back to x' + m.f.stretch()); });
test('open gap', n => { const m = new Machine(); m.gap = 'open'; m.boot(); m.start(); m.run(200000); check(n + ': no machining current, feed allowed', m.st === S.RUN && m.pulses.length === 0 && m.f.feed() === 1); check(n + ': STAT says open', m.lines.filter(l => l.startsWith('STAT')).pop().includes(',OPEN,')); });
test('refusals', n => { let m = new Machine(); m.run(1000); check(n + ': RESET just after power-up', m.cmd('RESET').includes('starting up')); m.run(600000); check(n + ': START before RESET', m.cmd('START').includes('SAFETY_LOCKED')); m.run(1e6); check(n + ': never resets by itself', m.st === S.LOCKED && m.rstSeen === 0); m.cmd('RESET'); m.run(500000); check(n + ': START before SET', m.cmd('START').includes('send SET first'));
  for (const a of [[1, 100, 50, 1, 100], [2001, 100, 50, 1, 100], [50, 1, 50, 1, 100], [50, 5001, 50, 1, 100], [50, 50, 51, 1, 100], [50, 50, 9, 1, 100], [50, 50, 50, 0, 100], [50, 50, 50, 9, 100], [50, 50, 50, 1, 9], [50, 50, 50, 1, 501]]) if (!m.cmd('SET', ...a).includes('OUT_OF_RANGE')) check(n + ' ' + a, false);
  check(n + ': bad text', ['-5', '5x', '', '99999999'].every(v => m.cmd('SET', v, 100, 50, 1, 100).includes('BAD_ARG')) && m.cmd('SET', 1).includes('BAD_ARG') && m.cmd('FOO').includes('UNKNOWN_OP')); check(n + ': settings still empty', m.cmd('GET_CFG').includes(',GET_CFG,0,'), m.cmd('GET_CFG'));
  m.cmd('SET', 50, 50, 50, 1, 100); const l = m.lines.length; m.send('CMD,99,START', true); m.drain(); check(n + ': damaged line ignored', m.st === S.READY && m.lines.slice(l).some(x => x.includes('BAD_CRC')));
  m.start(); check(n + ': RESET while running', m.cmd('RESET').includes('stop first') && m.st >= S.PROBE);
  const g = new Machine({ seed: 5 }); g.linkOn = 0; for (let i = 0; i < 200000; i++) g.f.rx(Math.floor(g.rnd() * 256), 5); g.drain(); check(n + ': random noise does nothing', g.st === S.LOCKED && g.rstSeen === 0);
  m = new Machine({ fault: 2 }); m.run(6e5); check(n + ': says WATCHDOG after a watchdog restart', m.st === S.LOCKED && m.fault === 'WATCHDOG'); m = new Machine({ fault: 3 }); m.run(6e5); check(n + ': wrong clock cannot be reset', m.cmd('RESET').includes('CLOCK')); });
test('READY never comes', n => { const w = new Machine(); w.canReady = 0; w.run(6e5); w.cmd('RESET'); w.run(4e6); const waiting = w.st === S.RESETTING; w.canReady = 1; w.run(3e5); check('slow mains supplies: READY after 4 s is accepted', waiting && w.st === S.READY);
  const m = new Machine(); m.canReady = 0; m.run(6e5); m.cmd('RESET'); m.run(5.2e6); check(n, m.fault === 'NO_READY' && m.st === S.LOCKED); const q = new Machine(); q.canReset = 0; q.run(6e5); q.cmd('RESET'); q.run(5.2e6); check('trip will not clear', q.fault === 'TRIP' && q.st === S.LOCKED && q.rstSeen === 1); });
test('clock wrap', n => { const m = new Machine({ base: 4294967296 - 1500000 }); const ok = m.boot() && m.start(); m.run(800000); check(n + ': runs through the 71-minute counter wrap', ok && m.st === S.RUN && m.now() < 1e6); });
test('current change', n => { const m = new Machine(); m.boot([5, 30, 50, 1, 100]); m.start(); m.run(30000); const done = m.f.train(); m.pulses = []; const t0 = m.t; m.cmd('SET', 5, 30, 25, 1, 100); m.run(20000); const q = m.pulses.filter(p => p.on > t0 + 100 * CY); check(n + ': waits, then teaches the channels', done === 0 && (q[0].on - t0) / CY > 2950 && q.slice(0, 32).every(p => p.h0 !== undefined) && m.f.iset() === 383 && m.f.train() === 0, `first pulse ${us(q[0].on - t0)} us later`); });
test('slow loop', n => { const m = new Machine({ loopUs: 200 }); m.boot([50, 100, 50, 8, 100]); m.start(); m.run(200000); const p = pulseFacts(m); check(n + ': 200 us loop still safe', m.st === S.RUN && p.duty <= 0.5 && !m.starved && !m.lost && p.onMax < 50.6, `${p.n} pulses`); });
console.log(fails ? fails + ' FAILED' : 'ALL PASSED'); process.exit(fails ? 1 : 0);
