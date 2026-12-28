// The simulated machine (real sketch + real Pico code) in real time, as a serial port on stdin/stdout. Lines starting with '!' set up the test.
import { Rig } from './rig.mjs';
const r = new Rig({ gap: 40 }); r.panel = 0; r.lines = []; r.usb = [];
let q = '', drop = 0, base = performance.now() - r.us / 1000, quiet = 0;
process.stdin.on('data', d => { q += d; let i; while ((i = q.indexOf('\n')) >= 0) { const l = q.slice(0, i); q = q.slice(i + 1); if (l[0] === '!') { const v = eval(l.slice(1)); if (l[1] === '?') process.stdout.write('?' + JSON.stringify(v) + '\n'); } else if (drop > 0 && /STOP|PSU_CUT,0/.test(l)) drop--; else if (!quiet) r.type(l + '\n'); } });
process.stdin.on('end', () => process.exit());
globalThis.setDrop = n => { drop = n; };
setInterval(() => { const t = Math.min((performance.now() - base) * 1000, r.us + 100000); let n = 0; while (r.us < t) r.step(); for (const l of r.lines) process.stdout.write(l + '\r\n'); r.lines = []; if (performance.now() - base - r.us / 1000 > 500) base = performance.now() - r.us / 1000; }, 5);
