"""Clicks through the real panel program while it talks to the simulated machine in real time.
Usage: python panel_check.py <edm_panel_qtpy folder> <screenshot folder>"""
import sys, os, subprocess, threading, queue, json, time, tempfile
sys.path.insert(0, sys.argv[1]); OUT = sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__))
import logging; logging.disable(logging.CRITICAL)
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
INI = os.path.join(tempfile.mkdtemp(), 'panel.ini')
import src.edm_serial as es
class Port:
    proc = None; q = queue.Queue(); ans = queue.Queue(); down = False; sent = []
    def __init__(self, port=None, baudrate=0, timeout=0.1):
        if Port.down: raise OSError('no port')
        self.is_open = True
        if not Port.proc:
            Port.proc = subprocess.Popen(['node', 'rig_server.mjs', 'logic.wasm', 'edm_pulse.pio.h', 'a.wasm'], cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            threading.Thread(target=self.pump, daemon=True).start()
    def pump(self):
        for l in Port.proc.stdout: (Port.ans if l[:1] == b'?' else Port.q).put(l)
    def reset_input_buffer(self): pass
    reset_output_buffer = reset_input_buffer
    def write(self, b):
        if Port.down: raise OSError('gone')
        Port.sent.append(b.decode().strip()); raw(b)
    def readline(self):
        if Port.down: raise OSError('gone')
        try: return Port.q.get(timeout=0.1)
        except queue.Empty: return b''
    def close(self): self.is_open = False
lock = threading.Lock()
def raw(b):
    with lock: Port.proc.stdin.write(b); Port.proc.stdin.flush()
def rig(js): raw(('!' + js + '\n').encode())
def ask(js): raw(('!?' .replace('?', '') + 'process.stdout.write("?"+JSON.stringify(' + js + ')+"\\n")\n').encode()); return json.loads(Port.ans.get(timeout=5)[1:])
es.serial.Serial = Port
import src.app_v2_fixed as av
av.QSettings = lambda *a: QSettings(INI, QSettings.Format.IniFormat)      # never the user's own saved settings
from src.app_v2_fixed import EDMPanelApp
app = QApplication([]); w = EDMPanelApp(port='SIM'); w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen); w.resize(1280, 800); w.show()
fails = 0
def check(n, ok, i=''):
    global fails; fails += not ok; print(('ok   ' if ok else 'FAIL ') + n + (f'  [{i}]' if i != '' else ''), flush=True)
def until(f, s):
    e = time.monotonic() + s
    while time.monotonic() < e:
        app.processEvents()
        if f(): return True
        time.sleep(0.005)
    return bool(f())
def shot(n): app.processEvents(); w.grab().save(os.path.join(OUT, n + '.png'))
asked = []; answer = [True]; during = [None]
def fake(self, text): asked.append(text); during[0] and during[0](); return answer[0]
from src.cut_screen import CutScreen; CutScreen._confirm = fake
assert w.settings.fileName().replace('\\', '/') == INI.replace('\\', '/') and w._z_zero_offset == 0.0
c = w.cut_screen; tabs = [w.tabs.tabText(i) for i in range(w.tabs.count())]
check('tabs', c is not None and tabs == ['Run', 'Cut', 'Setup', 'Alarms', 'Service'], tabs); w.tabs.setCurrentIndex(1)
check('not connected: START and Reset are off, STOP is on', not c.btn_start.isEnabled() and not c.btn_reset.isEnabled() and c.btn_stop.isEnabled()); 
check('connects and sees the supply locked', until(lambda: c.psu and c.psu.state == 'LOCKED', 6), c.supply.text()); shot('1_locked')
check('locked: START off, Reset on', not c.btn_start.isEnabled() and c.btn_reset.isEnabled())
c.btn_reset.click(); until(lambda: 0, .3); print('     after first press:', c.message.text()); until(lambda: 0, 1); c.btn_reset.click() if c.psu.state == 'LOCKED' else None; check('Reset supply makes it READY', until(lambda: c.psu.state == 'READY', 4) and until(c.btn_start.isEnabled, 1) and c.message.text() == 'Supply reset.', c.supply.text() + ' | ' + c.message.text())
for s, v in ((c.on, 20), (c.off, 40), (c.amps, 5), (c.channels, 4), (c.ign, 200)): s.setValue(v)
check('summary', 'Peak 20 A, average 6.7 A at most (33% on).' == c.summary.text(), c.summary.text()); c.off.setValue(5); check('warns that off time is stretched', 'lengthen the off time to 21 us: 50% on limit' in c.summary.text(), c.summary.text()); c.off.setValue(40)
c.on.setValue(200); c.off.setValue(200); c.channels.setValue(8); check('shows the 16 A average limit', c.summary.text() == 'Peak 40 A, average 16.0 A at most (40% on). The supply will lengthen the off time to 300 us: 16 A average limit.', c.summary.text()); shot('5_limit'); answer[0] = False; c.btn_start.click(); answer[0] = True; check('the START question shows the real off time', '200 us on, 300 us off (lengthened: 16 A average limit).' in asked[-1], asked[-1].split(chr(10))[0])
c.off.setValue(300); check('no note when nothing is lengthened', 'lengthen' not in c.summary.text(), c.summary.text()); c.on.setValue(20); c.off.setValue(40); c.channels.setValue(4)
pos = w.current_stat.pos; w._z_zero_offset = pos; c.depth_check.setChecked(True); c.depth.setValue(-400 / 2); check('depth outside travel blocks START', not c.btn_start.isEnabled(), c.depth_note.text()); c.depth.setValue(-1.0); check('depth uses the Z zero', abs(c.depth_abs() - (pos - 1)) < 1e-6 and c.btn_start.isEnabled(), c.depth_note.text()); shot('2_ready')
answer[0] = False; c.btn_start.click(); until(lambda: 0, 1); check('answering No does nothing', c.psu.cut == 'OFF' and not c.pending and 'staying with the machine' in asked[-1]); answer[0] = True
during[0] = lambda: (rig('r.m.trip=1'), until(lambda: c.psu.state == 'LOCKED', 2)); c.btn_start.click(); during[0] = None; until(lambda: 0, .8); check('trip while the question is open: no start', c.psu.cut == 'OFF' and 'no longer ready' in c.message.text(), c.message.text())
c.btn_reset.click(); until(lambda: c.psu.state == 'READY' and c.btn_start.isEnabled(), 5)
Port.sent.clear(); c.btn_start.click(); until(lambda: c.start_timer.isActive(), 1); w.btn_stop.click(); until(lambda: 0, 1.2); check('E-STOP during the start sequence cancels it', c.psu.cut == 'OFF' and not any('PSU_CUT,1' in x for x in Port.sent), c.message.text())
c.btn_start.click(); check('START cuts', until(lambda: c.psu.cut == 'ON' and c.psu.state == 'RUN', 3), c.message.text()); until(lambda: 0, 3)
q = ask('({on:r.m.pulses.at(-1).off-r.m.pulses.at(-1).on,mask:r.m.pulses.at(-1).mask})'); check('the supply runs what the screen shows', abs(q['on'] / 125 - 20.2) < .5 and q['mask'] == 0xF0, q); check('depth shown', c.values['valueDepth'].text() == 'Z -1.00 mm', c.values['valueDepth'].text())
check('jog, home, tare and sim are off during a cut', not any(x.isEnabled() for x in (w.run_pushButtonJogUp, w.run_pushButtonJogDown, w.run_pushButtonTare, w.run_checkBoxSim, w.btn_home))); w._on_log_line(''); check('supply lines stay out of the Service log', 'RX PSU' not in w.service_textEditOutput.toPlainText()); shot('3_cutting')
c.on.setValue(50); c.btn_apply.click(); until(lambda: 0, 1); q = ask('(r.m.pulses.at(-1).off-r.m.pulses.at(-1).on)/125'); check('Apply changes a running cut', 49 < q < 52 and c.psu.cut == 'ON', f'{q:.1f} us, {c.message.text()}')
c.on.setValue(200); c.off.setValue(200); c.channels.setValue(8); want = c.real_off()[0]; c.btn_apply.click(); until(lambda: 0, 1.5); q = ask('Math.min(...r.m.pulses.slice(-60).map((p,i,a)=>i?p.on-a[i-1].off:1e9))/125'); check('the supply really uses the off time shown', want == 300 and want <= q < want + 10, f'{q:.1f} us between pulses, screen says {want}'); c.on.setValue(50); c.off.setValue(40); c.channels.setValue(4); c.btn_apply.click(); until(lambda: 0, .5)
c.btn_stop.click(); check('STOP CUT stops', until(lambda: c.psu.cut == 'OFF', 1) and ask('r.cut') == 0, c.message.text()); check('jog comes back', w.run_pushButtonJogUp.isEnabled())
def go(): until(c.btn_start.isEnabled, 5); c.btn_start.click(); return until(lambda: c.psu and c.psu.cut == 'ON', 3)
check('starts again', go()); rig('setDrop(2)'); w.btn_stop.click(); check('a lost E-STOP is sent again', until(lambda: c.psu.cut == 'OFF', 2) and ask('r.cut') == 0)
go(); rig('r.m.faults=5'); check('channel fault is explained', until(lambda: c.psu.state == 'LOCKED' and '1, 3' in c.supply.text(), 2) and c.message.text().endswith('Overcurrent in a channel.'), c.supply.text() + ' | ' + c.message.text()); shot('4_fault'); rig('r.m.faults=0'); until(lambda: 0, .3); c.btn_reset.click(); until(lambda: c.psu.state == 'READY', 4)
c.depth.setValue(round((w.current_stat.pos - 0.04) - w._z_zero_offset, 2)); go(); check('finishes at depth', until(lambda: c.psu.cut == 'OFF', 15) and 'depth reached' in c.message.text(), c.message.text()); until(c.btn_start.isEnabled, 2); c.btn_start.click(); until(lambda: 'Not started' in c.message.text(), 2); check('start at depth: refusal is shown', 'already at depth' in c.message.text(), c.message.text())
c.depth_check.setChecked(False); rig('r.a.a_home(0)'); until(c.btn_start.isEnabled, 2); c.btn_start.click(); check('not homed: refusal is shown', until(lambda: 'home first' in c.message.text(), 2), c.message.text()); rig('r.a.a_home(1)')
go(); time.sleep(4.2); check('frozen window: machine stops by itself', ask('r.cut') == 0); check('and says so', until(lambda: 'lost panel' in c.message.text(), 3), c.message.text())
go(); Port.down = True; check('USB lost: screen says so, START off', until(lambda: not c.online, 3) and not c.btn_start.isEnabled(), c.supply.text()); time.sleep(0); until(lambda: 0, 2.5); check('USB lost: machine stopped', ask('r.cut') == 0); Port.down = False; check('reconnects', until(lambda: c.online and c.psu and c.psu.state == 'READY', 8))
rig('r.a.a_pin(7,0)'); check('servo alarm: START off', until(lambda: not c.btn_start.isEnabled(), 2)); rig('r.a.a_pin(7,1)'); until(lambda: 0, .3); w.btn_reset.click(); check('RESET clears it', until(c.btn_start.isEnabled, 2))
go(); w.clean_exit(); time.sleep(.3); check('closing the program stops the cut', ask('r.cut') == 0); check('settings are remembered, but not the depth tick', w.settings.value('cut/on') is not None and w.settings.value('cut/depth_check') is None)
print('ALL PASSED' if not fails else f'{fails} FAILED', flush=True); Port.proc.kill(); os._exit(bool(fails))
