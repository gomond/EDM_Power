# Protection trip checks. Values come from the KiCad netlist (revD.net); switches and delays are simple models
import re,math
from sx import parse
t=parse(open('revD.net',encoding='utf8').read()); g=lambda e,k:[i for i in e if isinstance(i,list) and i[0]==k]
VAL={str(g(c,'ref')[0][1]):str(g(c,'value')[0][1]) for x in g(t,'components') for c in g(x,'comp')}
def num(ref):
    v=VAL[ref].split()[0]; m=re.match(r'([\d.]+)(mR|R|k|uF|nF|pF)?(\d*)$',v)
    return float(m[1]+('.'+m[3] if m[3] else ''))*{'mR':1e-3,'R':1,'k':1e3,'uF':1e-6,'nF':1e-9,'pF':1e-12,None:1}[m[2]]
D=lambda a,b,v=3.3:v*num(b)/(num(a)+num(b))
oc=D('R921','R922')/(20*num('R909')); on=D('R923','R924')/(20*num('R909')); gap=D('R925','R926')*(num('R919')+num('R920'))/num('R920')
ref=D('R927','R928'); rn=num('R934')*ref/(3.3-ref); T=1/(1/298.15+math.log(rn/1e4)/3950)-273.15; ch=D('R116','R117',5)/.1; tau=num('R115')*num('C112')
print('Trip levels: gap %.0f A | conducting > %.1f A | gap low < %.1f V | heatsink %.0f C | channel average %.2f A, %.0f ms filter | loop needs %.1f V'%(oc,on,gap,T,ch,tau*1e3,ref*(num('R931')+num('R932'))/num('R932')))
# 1. channel average filter
def avg(I,ton,toff,tmax=.2):
    v=0;x=0;pk=0
    while x<tmax:
        v=I+(v-I)*math.exp(-ton/tau); x+=ton; pk=max(pk,v)
        if v>ch: return 'TRIPS at about %.0f ms'%(x*1e3)
        v*=math.exp(-toff/tau); x+=toff
    return 'no trip, peak reading %.2f A'%pk
for n,I,a,b in(('normal 5 A, 20us/20us',5,20e-6,20e-6),('normal 5 A, 2ms/2ms (worst)',5,2e-3,2e-3),('stuck on at 5 A',5,1e-4,0),('70% duty by mistake',5,7e-5,3e-5),('runaway hot 7.1 A, 50%',7.1,2e-5,2e-5),('runaway cold 8.8 A, 50%',8.8,2e-5,2e-5)): print('  channel: %-30s'%n,avg(I,a,b))
# 2. shorted Q2: gap current rise, trip and cutoff. Assumed: 1 uH supply lead, 47 uF C1, module drop 1.8 V, D2 0.8 V
def cut(L,vg,delay,other=0,C1=47e-6,Ls=1e-6):
    dt=5e-9;isup=other;ic=0;vc=33;f=other;va=0;x=0;tt=None;why='';pk=0;e=0;end=None
    while x<4e-3:
        oth=other if (tt is None or x<tt+1e-6) and vc>vg+2 else 0
        f+=(ic+oth-f)*dt/(num('R910')*num('C905')+.4e-6); va+=(ic-va)*dt/tau
        if tt is None and f>oc: tt=x+1.3e-6;why='fast trip'
        if tt is None and va>ch: tt=x+5e-6;why='channel average trip'
        o=tt is not None and x>tt+delay
        vs=(35-vc-110 if isup>0 else 0) if o else 35-1.8-.02*isup-vc
        isup=max(0,isup+vs/Ls*dt); vc+=(isup-ic-oth)/C1*dt
        ve=vc-.8-ic*.12
        ic=max(0,ic+(max(ve,-.8)-vg-.01*(ic+oth))/L*dt); pk=max(pk,ic+oth); e+=ic*ic*.1*dt
        if o and ic<1: end=x; break
        x+=dt
    return '%s at %.0f us, peak %.0f A, gap current gone by %.0f us, R2 takes %.2f J'%(why,tt*1e6,pk,end*1e6,e) if end else 'NOT CLEARED, peak %.0f A'%pk
for n,a in(('gap shorted, 0.25 uH',(.25e-6,3)),('gap shorted, 1 uH',(1e-6,3)),('arc 25 V, 0.25 uH',(.25e-6,25)),('arc 25 V, 1 uH',(1e-6,25)),('arc 25 V, 1 uH, 7 others on',(1e-6,25,35))):
    for d in(4e-6,8e-6): print('  Q2 shorted: %-28s switch-off %.0f us:'%(n,d*1e6),cut(a[0],a[1],d,*a[2:]))
