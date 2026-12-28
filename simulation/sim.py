import sys
from sx import parse
from ng import run,log
t=parse(open('sim.net',encoding='utf8').read()); g=lambda e,k:[i for i in e if isinstance(i,list) and i[0]==k]
VAL={str(g(c,'ref')[0][1]):str(g(c,'value')[0][1]) for x in g(t,'components') for c in g(x,'comp')}
PIN={}
import re
for x in g(t,'nets'):
    for e in g(x,'net'):
        nm=str(g(e,'name')[0][1]); nm='0' if nm=='GND' else re.sub(r'[^a-z0-9]+','_',nm.lower().replace('+','p').replace('/channel 1/','')).strip('_')
        for q in g(e,'node'): PIN[(str(g(q,'ref')[0][1]),str(g(q,'pin')[0][1]))]=nm
def P(r,p): return PIN[(r,str(p))]
def num(v): m=re.match(r'(\d+)R(\d*)',v); return v if not m else (m[1]+'.'+(m[2] or '0'))
FET={'big':dict(Kp=22,Cgs=9e-9,Cgdmax=3e-9,Cgdmin=1e-10,Cjo=1.5e-9,Rd=.03,Rg=1.5),
     'small':dict(Kp=10,Cgs=2e-9,Cgdmax=8e-10,Cgdmin=3e-11,Cjo=5e-10,Rd=.08,Rg=1.5)}
def net(fet='small',gbw=50e6,sr=100e6,ilim=.1,L=1e-6,n=8,ton=10e-6,vos=0,varc=25,over={},free=False,arcstep=None,tend=None,snub=None,rz=0):
    v={k:num(x) for k,x in VAL.items()}; v['C105']='100p'; v.update(over)
    el=P('R102',2); o=['* channel 1 from KiCad netlist']
    for r in ('R102','R105','R106','R107','R108','R109','R110','R111','C105','C106'):
        if r=='C105' and rz: o+=['Rz %s zz1 %g'%(P(r,1),rz),'C105 zz1 %s %s'%(P(r,2),v[r])]
        elif v[r]!='DNP': o.append('%s %s %s %s'%(r,P(r,1),P(r,2),v[r].replace('uF','u').replace('nF','n')))
    f=FET[fet]
    o+=['MQ102 %s %s %s fet'%(P('Q102',2),P('Q102',1),P('Q102',3)),
     '.model fet VDMOS(Vto=4 Kp=%g Cgs=%g Cgdmax=%g Cgdmin=%g a=0.5 Cjo=%g Rd=%g Rs=2m Rg=%g Rb=20m Is=1e-11 mtriode=1 Lambda=2m BV=250 IBV=250u)'%tuple(f[k] for k in('Kp','Cgs','Cgdmax','Cgdmin','Cjo','Rd','Rg')),
     'VD3 %s tvs 0'%P('D103',2),'DD103 tvs %s tv'%P('D103',1),'.model tv D(Is=1e-12 BV=160 IBV=1m Rs=7 Cjo=1n Vj=.7 M=.45)',
     'DD104 %s %s zz'%(P('D104',2),P('D104',1)),'.model zz D(Is=1e-12 BV=15 IBV=5m Rs=5 Cjo=150p)',
     'DD2 p33l %s blk'%P('D2',1),'.model blk D(Is=1e-9 N=1.6 Rs=20m Cjo=100p TT=5n)',
     'V33 %s 0 33'%P('D2',2),'Lbus %s p33l 0.4u'%P('D2',2),'Rbus %s p33l 50'%P('D2',2),
     'V12 %s %s 12'%(P('U103',4),P('U103',3)),'V5 %s %s 5'%(P('U105',1),el),
     'Vpwm %s %s 4.2'%(P('U104',6),el)]
    t0=1e-6; t1=2e-6; t2=t1+ton; tend=tend or t2+8e-6
    o+=['VOFF %s %s PULSE(5 0 %g 5n 5n %g 1)'%(P('U104',7),el,t1,ton),
     'SQ3 %s %s %s %s sq'%(P('Q103',3),P('Q103',2),P('Q103',1),P('Q103',2)),'.model sq SW(Vt=2.2 Vh=0.3 Ron=3 Roff=1e9)','Cq3 %s %s 16p'%(P('Q103',3),el)]
    p,m,out=P('U102',1),P('U102',2),P('U102',5); Ci=1e-9; gm=6.2832*gbw*Ci; Is=sr*Ci
    o+=['BU2 0 x I=%g*tanh(%g*(V(%s)-V(%s)+%g))'%(Is,gm/Is,p,m,vos),'CX x 0 1n','RX x 0 %g'%(1e5/gm),
     'DH x vh cl','VH vh 0 10.4','DLo vl x cl','VL vl 0 0.15','.model cl D(Is=1e-9 N=0.1)',
     'RX2 x x2 1k','CX2 x2 0 %g'%(1/(6.2832*3*gbw*1e3)),
     'BO %s %s I=%g*tanh((V(x2)-(V(%s)-V(%s)))/%g)'%(el,out,ilim,out,el,ilim*8),'Cin %s %s 5p'%(m,el)]
    # n channels share the cable: one channel sees n x L and n x R
    o+=['Lc %s gp %g'%(el,n*L),'Rcp %s gp %g'%(el,n*400),'Rc gp g2 %g'%(n*.01),'Rel %s 0 100k'%el]
    pts=[(0,120),(t0,120),(t0+5e-8,varc)]
    if arcstep: pts+=[(arcstep[0],varc),(arcstep[0]+1e-7,arcstep[1])]
    o+=['Vgap g2 0 PWL(%s)'%' '.join('%g %g'%q for q in pts)]
    if snub: o+=['Rsn %s sx %g'%(P('Q102',2),snub[0]),'Csn sx %s %g'%(P('Q102',3),snub[1])]
    if free: o+=['DF 0 %s fw'%el,'.model fw D(Is=1e-9 N=1.6 Rs=20m Cjo=100p TT=5n)']
    o+=['.options reltol=1e-3 abstol=1e-8 vntol=1e-5 method=gear itl4=200','.tran 5n %g 0 5n'%tend,'.end']
    return '\n'.join(o),t1,t2
def sim(**k):
    s,t1,t2=net(**k); el=P('R102',2); sn=P('R102',1); bus=P('Q102',2); gt=P('Q102',1)
    d=run(s,['time',el,sn,bus,gt,'vd3#branch',P('Q103',3)]); T=d['time']; I=[(a-b)/.1 for a,b in zip(d[sn],d[el])]
    vds=[a-b for a,b in zip(d[bus],d[sn])]; it=[-x for x in d['vd3#branch']]
    if sum(it)<0: it=[-x for x in it]
    n=len(T); integ=lambda f:sum((f[i]+f[i+1])/2*(T[i+1]-T[i]) for i in range(n-1))
    on=[i for i in range(n) if t1<=T[i]<=t2]; tail=[I[i] for i in on if T[i]>t2-.1*(t2-t1)]
    fin=sum(tail)/len(tail); r=next((T[i]-t1 for i in on if I[i]>=4.5),None)
    # settle: last time outside +-5% of 5 A
    bad=[T[i] for i in on if abs(I[i]-5)>.25]; st=(max(bad)-t1) if bad else 0
    fall=next((T[i]-t2 for i in range(n) if T[i]>t2 and I[i]<.25),None)
    pq=[a*b for a,b in zip(vds,I)]
    return dict(T=T,I=I,vds=vds,vg=[a-b for a,b in zip(d[gt],d[sn])],vel=d[el],ref=d[P('Q103',3)],fin=fin,rise=r,settle=st if st<(t2-t1)*.99 else None,peak=max(I[i] for i in on),
      fall=fall,vpk=max(vds),Etvs=integ([abs(a*b) for a,b in zip(it,vds)]),Eq=integ([max(x,0) for x in pq]),pre=max([abs(I[i]) for i in range(n) if .3e-6<T[i]<.95e-6]),ripple=max(tail)-min(tail),t1=t1,t2=t2,k=k)
us=lambda x:'  -- ' if x is None else '%4.2f'%(x*1e6)
def row(n,r): print('%-34s rise90 %s settle5%% %s us  peak %.2f A  final %.2f A (rip %.2f) fall %s  Vds pk %.0f  Etvs %.0f uJ Eq2 %.0f uJ pre %.3f A'%(n,us(r['rise']),us(r['settle']),r['peak'],r['fin'],r['ripple'],us(r['fall']),r['vpk'],r['Etvs']*1e6,r['Eq']*1e6,r['pre']))
