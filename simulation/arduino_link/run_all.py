# Runs every link test, several at a time. Usage: python run_all.py [arduino.wasm]
import subprocess,sys,concurrent.futures as C
a=[ 'logic.wasm','edm_pulse.pio.h',sys.argv[1] if len(sys.argv)>1 else 'a.wasm']
names=subprocess.run(['node','link_check.mjs',*a,'list'],capture_output=True,text=True).stdout.split('\n')
def run(n): return subprocess.run(['node','link_check.mjs',*a,n],capture_output=True,text=True,timeout=170)
with C.ThreadPoolExecutor(6) as x: R=list(x.map(run,[n for n in names if n]))
for r in R: print(r.stdout+r.stderr[-300:],end='')
bad=sum(r.returncode!=0 for r in R); print('ALL PASSED' if not bad else '%d TESTS FAILED'%bad); sys.exit(bad>0)
