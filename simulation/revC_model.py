# Rev C channel, topology and values from the KiCad netlist (revC.net); generic part models
import re,sys
from sx import parse
from ng import run,log
t=parse(open('revC.net',encoding='utf8').read()); g=lambda e,k:[i for i in e if isinstance(i,list) and i[0]==k]
VAL={str(g(c,'ref')[0][1]):str(g(c,'value')[0][1]) for x in g(t,'components') for c in g(x,'comp')}
PIN={}
for x in g(t,'nets'):
    for e in g(x,'net'):
        nm=str(g(e,'name')[0][1]); nm='0' if nm=='GND' else re.sub(r'[^a-z0-9]+','_',nm.lower().replace('+','p').replace('/channel 1/','')).strip('_')
        for q in g(e,'node'): PIN[(str(g(q,'ref')[0][1]),str(g(q,'pin')[0][1]))]=nm
P=lambda r,p:PIN[(r,str(p))]
def num(v):
    v=v.split()[0]
    m=re.match(r'(\d+)([Rk])(\d*)$',v)
    return (m[1]+'.'+(m[3] or '0')+('k' if m[2]=='k' else '')) if m else v.replace('uF','u').replace('nF','n')
FET={'small':dict(Kp=10,Cgs=2e-9,Cgdmax=8e-10,Cgdmin=3e-11,Cjo=5e-10,Rd=.08),'big':dict(Kp=22,Cgs=9e-9,Cgdmax=3e-9,Cgdmin=1e-10,Cjo=1.5e-9,Rd=.03),
 # IXTP30N25L2 fitted by eye to datasheet DS100919B typical curves; Crss(Vds) is the separate CGD element
 'ixtp':dict(Kp=3.3,Cgs=3e-9,Cgdmax=2e-12,Cgdmin=1e-12,Cjo=1.5e-9,Rd=.06,crss=True)}
def net(fet='small',L=1e-6,n=8,ton=20e-6,per=40e-6,N=100,hs=10e-6,he=.5e-6,duty=.767,vto=4,ron=4.6,vl0=5.0,steps=(),q4hot=False,over={},samp_until=None,extra='',tail=2e-6,longlast=None,varc=25,vz=None):
    v={k:num(x) for k,x in VAL.items()}; v.update(over); el=P('R102',2); o=['* rev C']
    for r in sorted(VAL):
        if re.match(r'[RC]1\d\d$',r) and r not in('C101','C107','C102','C103','C104','C108','C110','C111') and v[r]!='DNP': o.append('%s %s %s %s'%(r,P(r,1),P(r,2),v[r]))
    f=FET[fet]; gi=P('Q102',1)
    if f.get('crss'):
        gi='gint'; vd='max(V(%s,gint),0)'%P('Q102',2)
        o+=['RGint %s gint 1.5'%P('Q102',1),"CGD %s gint C='125p+505p*(1-tanh((%s-17)/2.5))+3400p*exp(-%s/3.2)'"%(P('Q102',2),vd,vd)]
    o+=['MQ102 %s %s %s fet'%(P('Q102',2),gi,P('Q102',3)),
     '.model fet VDMOS(Vto=%g Kp=%g Cgs=%g Cgdmax=%g Cgdmin=%g a=0.5 Cjo=%g Rd=%g Rs=2m Rg=1.5 Rb=20m Is=1e-11 mtriode=1 Lambda=2m BV=250 IBV=250u)'%(vto,f['Kp'],f['Cgs'],f['Cgdmax'],f['Cgdmin'],f['Cjo'],f['Rd']),
     'VD3 %s tvs 0'%P('D103',2),'DD103 tvs %s tv'%P('D103',1),'.model tv D(Is=1e-12 BV=160 IBV=1m Rs=7 Cjo=1n Vj=.7 M=.45)',
     'DD104 %s %s z15'%(P('D104',2),P('D104',1)),'.model z15 D(Is=1e-12 BV=15 IBV=5m Rs=5 Cjo=150p)',
     'DD105 %s %s z68'%(P('D105',2),P('D105',1)),'.model z68 D(Is=1e-12 BV=%g IBV=5m Rs=5 Cjo=150p)'%(vz or float(VAL['D105'].rstrip('V'))),
     'QQ104 %s %s %s npn'%(P('Q104',3),P('Q104',1),P('Q104',2)),'.model npn NPN(Is=%g Bf=200 Vaf=70 Ikf=.07 Cje=5p Cjc=4p Tf=.4n Tr=200n Rb=10 Rc=1)'%(6.7e-15*(250 if q4hot else 1)),
     # D2 and D6 are shared by the active channels: scale as one channel's share
     'DD2 p33l %s blk'%P('D2',1),'DD6 %s %s blk'%(P('D6',2),P('D6',1)),'.model blk D(Is=1e-9 N=1.6 Rs=20m Cjo=100p TT=5n)',
     'V33 %s 0 33'%P('D2',2),'Lbus %s p33l 0.4u'%P('D2',2),'Rbus %s p33l 50'%P('D2',2),
     'V12 %s %s 12'%(P('U103',4),P('U103',3)),'V5 %s %s 5'%(P('U105',1),el),'Vpwm %s %s %g'%(P('U104',13),el,5*duty)]
    # control: OFF and HOLD (high = hold)
    last=2e-6+(N-1)*per; tl=longlast or ton
    def pwl(name,node,edges,v0):
        o.append('V%s %s %s PWL(0 %g %s)'%(name,node,el,v0,' '.join('%.9g %g %.9g %g'%(a,x,a+1e-8,y) for a,x,y in edges)))
    e=[];h=[]
    for k in range(N):
        a=2e-6+k*per; w=tl if k==N-1 else ton
        e+=[(a,5,0),(a+w,0,5)]
        if samp_until is None or k<samp_until: h+=[(a+hs,5,0),(a+w-he,0,5)]
    pwl('OFF',P('U104',14),e,5); 
    if h: pwl('HOLD',P('U104',12),h,5)
    else: o.append('VHOLD %s %s 5'%(P('U104',12),el))
    # U8 OR -> U6 : closed when output low, 30 ns
    o+=['BU8 or0 0 V=(((V(%s)-V(%s))>2.5)||((V(%s)-V(%s))>2.5)) ? 5 : 0'%(P('U108',1),el,P('U108',2),el),'RU8 or0 or1 1k','CU8 or1 0 30p',
        'SU6 %s %s 0 or1 s6'%(P('U106',3),P('U106',4)),'.model s6 SW(Vt=-2.5 Vh=.2 Ron=1.5 Roff=1e9)','CU6 %s %s 20p'%(P('U106',4),el)]
    # U7: IN high -> S2 (pin 8, ELECTRODE), low -> S1 (pin 2, VLVL). about 150 ns, break before make
    o+=['BU7 u7 0 V=V(%s)-V(%s)'%(P('U107',6),el),'RU7 u7 u7d 1k','CU7 u7d 0 150p',
        'SU7A %s %s 0 u7d s7a'%(P('U107',2),P('U107',1)),'.model s7a SW(Vt=-1.5 Vh=.1 Ron=%g Roff=1e9)'%ron,
        'SU7B %s %s u7d 0 s7b'%(P('U107',8),P('U107',1)),'.model s7b SW(Vt=3 Vh=.1 Ron=%g Roff=1e9)'%ron,'CU7d %s %s 30p'%(P('U107',1),el)]
    # U2 OPA197: 10 MHz, 20 V/us, 65 mA, rail to rail
    p,m,out=P('U102',3),P('U102',2),P('U102',6); gm=6.2832*10e6*1e-9
    o+=['BU2 0 x I=20m*tanh(%g*(V(%s)-V(%s)))'%(gm/20e-3,p,m),'CX x 0 1n','RX x 0 %g'%(1e6/gm),'DH x vh cl','VH vh 0 11.9','DLo vl x cl','VL vl 0 .1','.model cl D(Is=1e-9 N=.1)',
        'BO %s %s I=65m*tanh((V(x)-(V(%s)-V(%s)))/3)'%(el,out,out,el)]
    vr=5*duty*300/2300
    o+=['Lc %s gp %g'%(el,n*L),'Rcp %s gp %g'%(el,n*400),'Rc gp g2 %g'%(n*.01),'Rel %s 0 100k'%el]
    pts=[(0,varc)]
    for a,b in steps: pts+=[(a,pts[-1][1]),(a+1e-7,b)]
    if len(pts)==1: pts.append((1,varc))
    e0=varc
    fb=P('U102',2)
    o+=['Vgap g2 0 PWL(%s)'%' '.join('%.9g %g'%q for q in pts),
        '.ic v(%s)=%g v(%s)=%g v(%s)=%g v(%s)=%g v(%s)=%g v(x)=%g'%(el,e0,P('C109',1),e0+vl0,out,e0+vl0,fb,e0+vr,P('C106',1),e0+vr,vl0),
        '.options reltol=2e-3 abstol=1e-8 vntol=1e-5 method=gear itl4=200','.tran 20n %g 0 40n'%(last+tl+tail),'.end']
    return '\n'.join(o),last,tl
us=lambda x:' -- ' if x is None else '%.2f'%(x*1e6)
def sim(**k):
    s,a,ton=net(**k); el,sn,bus,gt=P('R102',2),P('R102',1),P('Q102',2),P('Q102',1); vl=P('C109',1)
    d=run(s,['time',el,sn,bus,gt,vl,'vd3#branch']); T=d['time']; per=k.get('per',40e-6)
    I=[(x-y)/.1 for x,y in zip(d[sn],d[el])]; lv=[x-y for x,y in zip(d[vl],d[el])]; vds=[x-y for x,y in zip(d[bus],d[sn])]
    w=[i for i in range(len(T)) if a<=T[i]<=a+ton]; tl=[I[i] for i in w if a+.8*ton<T[i]<a+ton]; fin=sum(tl)/len(tl)
    w2=[i for i in range(len(T)-1) if T[i]>=a]
    en=lambda f:sum(f(i)*(T[i+1]-T[i]) for i in w2)
    late=lambda k_:(lambda q:sum(q)/len(q) if q else 0)([I[i] for i in range(len(T)) if 2e-6+k_*per+.8*k.get('ton',20e-6)<T[i]<2e-6+k_*per+k.get('ton',20e-6)])
    return dict(T=T,I=I,a=a,lv=lv,fin=fin,peak=max(I[i] for i in w),ever=max(I),rip=max(tl)-min(tl),rise=next((T[i]-a for i in w if I[i]>=.9*fin),None),
      fall=next((T[i]-a-ton for i in range(len(T)) if T[i]>a+ton and I[i]<.25),None),over=sum(T[i+1]-T[i] for i in w if i+1<len(T) and I[i]>1.1*fin),
      vpk=max(vds[i] for i in w2),D3=en(lambda i:abs(d['vd3#branch'][i]*vds[i])),Q2=en(lambda i:max(0,vds[i]*I[i])),lvf=lv[-1],late=late)
def line(r): return 'rise %s fall %s peak %.2f(>110%% %sus) final %.2f rip %.2f Vds %.0f D3 %.1fuJ Q2 %.0fuJ VLVL %.2f ever %.2f'%(us(r['rise']),us(r['fall']),r['peak'],us(r['over']),r['fin'],r['rip'],r['vpk'],r['D3']*1e6,r['Q2']*1e6,r['lvf'],r['ever'])
