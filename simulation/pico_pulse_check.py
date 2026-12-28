# Runs edm_pulse.pio cycle by cycle (8 ns) against a simple gap: handover, short pulses, open gap, shorts.
import re,sys,os
HERE=os.path.dirname(os.path.abspath(__file__)); F=next(p for p in(os.path.join(HERE,'edm_pulse.pio'),os.path.join(HERE,'..','control','firmware','edm_pico','edm_pulse.pio')) if os.path.exists(p))
def load():
    P=[];L={}
    for q in open(F):
        q=q.split(';')[0].strip()
        if q.startswith('.program') and P: break        # the file's second program reads the status inputs
        if not q or q[0]=='.': continue
        if q.endswith(':'): L[q[:-1]]=len(P); continue
        m=re.match(r'(.*?)\s+side (\d)(?:\s*\[(\d+)\])?$',q); P.append((m[1].replace(',',' ').split(),int(m[2]),int(m[3] or 0)))
    assert len(P)<=32 and all(d<8 for _,_,d in P); return P,L
P,L=load()
def run(words,gap,T):
    """gap(t_ns, ign_on_since, chan_on_since) -> GAP_LOW at the Pico pin. Returns edges and results"""
    pc=0;x=y=osr=isr=0;pins=255;side=2;wait=0;t=0;fifo=list(words);out=[];ev=[(0,255,2)];ig=ch=None;sy=[1,1]
    while t<T:
        low=gap(t,ig,ch); pin=sy.pop(0); sy.append(low)     # two-stage input synchroniser
        if wait: wait-=1
        else:
            op,s,d=P[pc]; nx=(pc+1)%len(P); stall=False
            if op[0]=='pull':
                if fifo: osr=fifo.pop(0)
                else: stall=True
            elif op[0]=='out':
                n=int(op[2]); v=osr&((1<<n)-1); osr>>=n
                if op[1]=='x': x=v
                elif op[1]=='y': y=v
                elif op[1]=='pins': pins=v
            elif op[0]=='set': x=int(op[2])
            elif op[0]=='mov':
                if op[1]=='pins': pins=255
                else: isr=y
            elif op[0]=='push': out.append((t,isr))
            elif op[0]=='jmp':
                if op[1]=='pin': j=pin; nx=L[op[2]] if j else nx
                elif op[1]=='!x': nx=L[op[2]] if x==0 else nx
                elif op[1] in('x--','y--'):
                    v=x if op[1][0]=='x' else y; nx=L[op[2]] if v else nx; v=(v-1)&0xffffffff
                    if op[1][0]=='x': x=v
                    else: y=v
                else: nx=L[op[1]]
            side=s
            if not stall: pc=nx; wait=d
            if (pins,side)!=ev[-1][1:]: ev.append((t+8,pins,side))
            if side&1 and ig is None: ig=t+8
            if not side&1: ig=None
            if pins!=255 and ch is None: ch=t+8
            if pins==255: ch=None
        t+=8
    return ev,out
def word(timeout,on,hold,off,mask=0): return [int(timeout*1e3/64)|int(on*1e3/64)<<16, mask|int(hold*1e3/64)<<8|int(off*1e3/64)<<16]
CMP=170; UP=1500   # ns: comparator delay, slowest gap charge (section 24)
def gap(fire): # fires `fire` ns after ignition turns on; None = never; 0 = shorted
    st={'f':None,'i':None}
    def g(t,ig,ch):
        if ig is None: 
            if st['f'] is not None: st['f']=None
            return 1
        if fire==0: return 1
        if t-ig<UP: return 1
        return 1 if fire is not None and t-ig>=fire+CMP else 0
    return g
def show(nm,w,f,T,n=1):
    ev,out=run(w*n,gap(f),T); ig=[e[0] for e,p in zip(ev[1:],ev) if e[2]&1 and not p[2]&1]; on=[e[0] for e,p in zip(ev[1:],ev) if e[1]!=255 and p[1]==255]; off=[e[0] for e,p in zip(ev[1:],ev) if e[1]==255 and p[1]!=255]
    hl=[e[0] for e,p in zip(ev[1:],ev) if not e[2]&2 and p[2]&2]; hh=[e[0] for e,p in zip(ev[1:],ev) if e[2]&2 and not p[2]&2]
    r='ignition at %.2f us'%(ig[0]/1e3)
    if on: r+=' | fired -> channel command %.0f ns'%(on[0]-ig[0]-(f if f else 0)) if f else ' | channel command %.2f us after ignition (gap never rose)'%((on[0]-ig[0])/1e3)
    if on and off: r+=' | on for %.2f us'%((off[0]-on[0])/1e3)
    if hl: r+=' | HOLD low %.2f us, back high %.0f ns before off'%((hh[0]-hl[0])/1e3,off[0]-hh[0])
    if not on: r+=' | no machining pulse, ignition off after %.2f us'%((next(e[0] for e in ev if e[0]>ig[0] and not e[2]&1)-ig[0])/1e3)
    if len(ig)>1: r+=' | next pulse %.2f us later'%((ig[1]-ig[0])/1e3)
    print('%-34s'%nm,r,'| result',['none' if v==0xffffffff else v for _,v in out][:3]); return on,off,ig
print('program length',len(P),'of 32')
worst=0
for f in range(2100,2700,8):
    on,off,ig=(lambda ev:([e[0] for e,p in zip(ev[1:],ev) if e[1]!=255 and p[1]==255],0,[e[0] for e,p in zip(ev[1:],ev) if e[2]&1 and not p[2]&1]))(run(word(100,5,0,5),gap(f),9000)[0]); worst=max(worst,on[0]-ig[0]-f)
print('worst gap-fired to channel command: %d ns, of which comparator %d'%(worst,CMP))
show('5 us on, 10 us off',word(1000,5,0,10),4000,40000,2)
show('20 us on, HOLD 5 us',word(1000,15,5,20),30000,120000,2)
show('shortest useful, 2 us on',word(1000,2,0,2),4000,30000,2)
show('2 ms on, HOLD 16 us',word(4000,1984,16,2000),50000,2200000)
show('gap never fires, 100 us limit',word(100,5,0,10),None,140000)
show('shorted gap',word(100,5,0,50),0,80000,2)
show('4 channels only',word(100,5,0,10,0xF0),4000,20000)
