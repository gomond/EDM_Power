# Ignition stage: Q1 high side, 75 ohm after it, D1, gap and cable, comparator, handover timer, trip. Generic models.
import sys
from concurrent.futures import ProcessPoolExecutor
import ng
# RT/CT timer, delays: opto 0.3us (worst 0.5), comparator 55ns, logic 30ns
def net(v=120,tb=20e-6,varc=25,rshort=0,cab=3e-9,lcab=.5e-6,ton=60e-6,trip=None,rt=6.8e3,ct=470e-12,dopt=.3e-6,mach=40,tm=1.2e-6,lres=5e-6,tend=100e-6,rg=22,off=10e-6,clr=None,vth=1.3):
    fire='v(tbk)' if not rshort else '0'
    return f'''* ignition
.param rx=1
Vs v120 0 {v}
Lf v120 d0 0.3u
Rf d0 d 0.4
Cb d dc 100u ic={v}
Rcb dc 0 0.4
Cfilm d 0 1u ic={v}
Vcmd cmd 0 pulse(0 3.3 2u 10n 10n {ton} 1)
Vtrip trip 0 {'0' if trip is None else 'pwl(0 0 %g 0 %g 3.3)'%(trip,trip+20e-9)}
* gate drive: opto output 15 V referred to source
Bled led 0 v=0.125*(1+tanh((v(cmd)-1.65)*20))*(1+tanh((v(tc)-{vth})*20))*(1+tanh((1.5-v(trip))*20))
Rled led ledr 100
Cled ledr 0 100p
Aopt %vd(ledr 0) %vd(ldl 0) dly
.model dly gain(gain=1)
Tdl ledr 0 ldl 0 z0=100 td={dopt}
Rdl ldl 0 100
Bdrv go s v= 0.1+7.45*(1+tanh((v(ldl)-0.2)*40))
Rg go g {rg}
Rgs g s 10k
M1 d g s s irf L=1u W=1
.model irf nmos(level=1 vto=3.5 kp=14 lambda=0 rd=0.08 rs=0.03 cbd=0)
Cgs g s 1.1n
Cgd g d 60p
Cds d s 180p
Dbody s d dsi
Dfw 0 s dsi
.model dsi d(is=1e-9 n=1.6 rs=0.05 cjo=60p tt=20n bv=400)
R1 s r1 75
L1 r1 a {lres}
D1 a el dsi
Rbl el 0 10k
Rgapsense el 0 102k
* electrode lane, cable, gap
Cel el 0 1n
Lcab el gp {lcab}
Rcab el gp 100
Ccab gp 0 {cab}
Vtb tbk 0 pwl(0 0 {tb} 0 {tb+50e-9} 1 {'%g 1 %g 0'%(clr,clr+1e-7) if clr else '1 1'})
Bgap gp 0 i= {f'v(gp)/{rshort}' if rshort else f'{fire}*(v(gp)-{varc})/0.2*0.5*(1+tanh((v(gp)-{varc})*5))'}
* comparator with divider and hysteresis (threshold 40 V falling, about 45 rising), 55 ns
Rd1 el dv 99.8k
Rd2 dv 0 2.2k
Cd dv 0 20p
Bcmp cmpx 0 v= 3.3*(1+tanh((v(ref)-v(dv))*300))
Bref ref 0 v= 0.844+0.101*v(lowd)/3.3
Rcz cmpx cmp 1k
Tcm cmp 0 lowd 0 z0=1k td=55n
Rcm lowd 0 1k
Bg1 g1 0 v= 3.3-0.825*(1+tanh((v(cmd)-1.65)*20))*(1+tanh((v(lowd)-0.8)*20))
Rt tc g1 {rt}
Dt tc g1x dt
Vdt g1x g1 0
Dt2 g1 tc dt
.model dt d(is=2e-9 n=1.8 rs=5)
Ct tc 0 {ct} ic=3.3
* machining current after handover: starts tm after LOW is seen, once the gap was high
Bmon mon 0 v= v(lowd)
Vm mst 0 pwl(0 0 {tb+tm} 0 {tb+tm+.8e-6} {0 if rshort else mach} {min(ton+2e-6,1)} {0 if rshort else mach} {min(ton+2e-6,1)+1e-6} 0)
Bm 0 el i= v(mst)*0.5*(1+tanh((33.5-v(el))*2))
.tran 5n {tend} 0 10n uic
.end'''.replace('Aopt %vd(ledr 0) %vd(ldl 0) dly\n.model dly gain(gain=1)\n','').replace('Dt tc g1x dt\nVdt g1x g1 0\n','')
V=['time','el','s','d','g','tc','ledr','lowd','r1','a','gp']
def one(j):
    n,k=j
    try: o=ng.run(net(**k),V)
    except Exception as e: return n,'NO RESULT '+str(e)[-200:]
    T=o['time']; I=[(a-b)/75 for a,b in zip(o['s'],o['r1'])]; tb=k.get('tb',20e-6)
    on=next((t for t,x in zip(T,I) if x>.05),None); E=sum(.5*(I[i]**2+I[i+1]**2)*75*(T[i+1]-T[i]) for i in range(len(T)-1))
    t100=next((t for t,x in zip(T,o['el']) if x>90),None)
    ref=2e-6 if k.get('rshort') else k.get('trip') or tb; offt=next((t for t,g,s in zip(T,o['g'],o['s']) if t>ref+.15e-6 and g-s<3),None)
    P=[(d-s)*(i+(s2-s)*0) for d,s,i,s2 in zip(o['d'],o['s'],I,o['s'])]; Eq=sum((P[i]+P[i+1])/2*(T[i+1]-T[i]) for i in range(len(T)-1) if P[i]>0)
    vds=max(d-s for d,s in zip(o['d'],o['s'])); vgs=(min(g-s for g,s in zip(o['g'],o['s'])),max(g-s for g,s in zip(o['g'],o['s'])))
    lw=next((t for t,x in zip(T,o['lowd']) if t>ref and x>1.65),None)
    bounce=sum(1 for i in range(1,len(T)) if T[i]>ref+.0 and o['lowd'][i-1]<=1.65<o['lowd'][i]); re=sum(1 for i in range(1,len(T)) if o['g'][i-1]-o['s'][i-1]<=5<o['g'][i]-o['s'][i])
    f=lambda t,r:'-' if t is None else '%.2f'%((t-r)*1e6)
    return n,f"gap up in {f(t100,2e-6)} us | low seen after {f(lw,ref)} us, Q1 off after {f(offt,ref)} us | peak {max(I):.2f} A, resistor {E*1e3:.2f} mJ, Q1 {Eq*1e6:.0f} uJ | Q1 Vds max {vds:.0f} V, Vgs {vgs[0]:.1f}..{vgs[1]:.1f} | turn-ons {re} low edges {bounce} | electrode {min(o['el']):.0f}..{max(o['el']):.0f} V"
J=[('normal',{}),('fires at once (0.3 us after)',dict(tb=2.9e-6)),('late, 45 us',dict(tb=45e-6)),('slow opto 0.5 us',dict(dopt=.5e-6)),('big cable 10 nF, 2 uH',dict(cab=10e-9,lcab=2e-6)),('short cable 0.3 nF, 0.1 uH',dict(cab=.3e-9,lcab=.1e-6)),
('135 V supply',dict(v=135)),('100 V supply',dict(v=100)),('arc 18 V',dict(varc=18)),('arc 30 V',dict(varc=30)),('no machining current',dict(mach=0)),('40 uH resistor',dict(lres=40e-6)),
('gap shorted 0.05 ohm',dict(rshort=.05)),('dirty gap 20 ohm',dict(rshort=20)),('dirty gap 47 ohm',dict(rshort=47)),('never fires, 60 us',dict(tb=1)),('trip while waiting',dict(tb=1,trip=30e-6)),('timer -20%',dict(ct=376e-12)),('timer +20%',dict(ct=564e-12)),('logic threshold high',dict(vth=1.6)),('logic threshold low',dict(vth=.66)),('arc goes out, gap reopens',dict(clr=40e-6,mach=0))]
if __name__=='__main__':
    with ProcessPoolExecutor(6) as p:
        for n,r in p.map(one,J): print('%-30s'%n,r,flush=True)
