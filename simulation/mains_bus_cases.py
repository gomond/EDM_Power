# 35 V bus: current-limited supply + storage capacitors + Q903 + 4 add-on boards, 8 channels. Simple time stepping, no KiCad needed.
# Assumed: capacitor resistances, lead inductance ignored, IGBT 0.9 V + 12 mohm, ideal 5 A channels,
# supply = regulated source that cannot exceed its limit, then series resistor rs (R1 on the mains sheet). 17.4 A is the lowest limit of an
# LRS-600-36; 33 A is an LRS-600N2-36, which allows twice its rating for up to 5 s if the average stays under 16.6 A.
import math
def run(ilim, on, off, amps=40, cb=.022, rb=.015, ca=5.64e-3, ra=.0023, vs=36.0, rs=.01, cycles=None, tend=1.0):
    T=on+off; dt=min(on,off)/60; dt=min(dt,2e-5); n=int(tend/dt); vb=va=vs; vb=vs; va=vs-1.4; t=0; lo=99; q=q2=k=qa=0; isum=0; lim=0
    for i in range(n):
        load=amps if (t%T)<on else 0.
        # node voltages: b (bulk side), a (board side); two linear equations with the supply either regulating or limiting
        def solve(cc):
            # b: is+(vb-Vb)/rb - iq=0 ; a: iq+(va-Va)/ra-load=0 ; iq=(Vb-Va-.9)/.012 (>=0)
            for q_on in (1,0):
                g=1/.012 if q_on else 0; gs=0 if cc else 1/rs
                a11=1/rb+g+gs; b1=vb/rb+g*.9+(ilim if cc else vs/rs); a22=1/ra+g; b2=va/ra-g*.9-load
                D=a11*a22-g*g; Vb=(b1*a22+g*b2)/D; Va=(b2*a11+g*b1)/D; iq=(Vb-Va-.9)*g
                if iq>=0: break
            return Vb,Va,iq,(ilim if cc else (vs-Vb)/rs)
        Vb,Va,iq,Is=solve(0)
        if Is>ilim: Vb,Va,iq,Is=solve(1)
        if Is<0: Is=0
        ib=Is-iq; ia=iq-load; vb+=ib*dt/cb; va+=ia*dt/ca; t+=dt
        if i>n//2:
            k+=1; q2+=ib*ib; qa+=ia*ia; isum+=Is; lim+=Is>=ilim-1e-6
            if load: lo=min(lo,Va)
    return lo,math.sqrt(q2/k),math.sqrt(qa/k)/12,isum/k,100*lim/k
if __name__=='__main__':
    print('on/off us  amps  limit  R1 ohm  storage | lowest board V  storage ripple A  ripple per add-on cap A  supply avg A  time in limit %')
    B={.01:.02,.03:.0067,.044:.0075}      # storage farads: assumed resistance
    for on,off,amps in((2000,3000,40),(2000,2000,30),(1000,1500,40),(500,750,40),(200,300,40),(100,150,40),(50,75,40)):
        for ilim,rs,cb in((17.4,.01,.03),(17.4,.1,.03),(33,.1,.01),(33,.1,.03),(33,.1,.044)):
            r=run(ilim,on*1e-6,off*1e-6,amps,cb,B[cb],rs=rs)
            print('%5d/%-5d %3d %6.1f %6.2f %5.0f mF | %5.1f  %5.1f  %5.2f  %5.1f  %4.0f'%(on,off,amps,ilim,rs,cb*1e3,*r),flush=True)
