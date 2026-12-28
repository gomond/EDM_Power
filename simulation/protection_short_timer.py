# short timer, using channel waveforms from the Rev C model
from multiprocessing import Pool
import math
def job(j):
    e=''
    for dv in(0,.03,-.03,.06):
        try:
            k=dict(j[1]); k['vl0']+=dv; k['L']*=1+3*abs(dv); return one((j[0],k))
        except Exception as x: e=repr(x)
    return j[0],'NO RESULT, simulation did not converge: '+e
def one(j):
    import revC_model as m, protection_levels as pv
    n,k=j; k=dict(k); s,a,ton=m.net(fet='ixtp',tail=k['per']-k['ton'],**k); el,sn=m.P('R102',2),m.P('R102',1)
    d=m.run(s,['time',el,sn]); Tm=d['time']; nn=k['n']; w=[i for i in range(len(Tm)-1) if Tm[i]>=a]
    I=[(x-y)/.1*nn for x,y in zip(d[sn],d[el])]; V=d[el]
    hi=sum(Tm[i+1]-Tm[i] for i in w if I[i]>pv.on and V[i]<pv.gap)/(Tm[w[-1]+1]-Tm[w[0]]); lvl=hi*3.15+(1-hi)*.15
    pk=max(I[i] for i in w); f=0; fm=0
    for i in w: f+=(I[i]-f)*(1-math.exp(-(Tm[i+1]-Tm[i])/1.4e-6)); fm=max(fm,f)
    r=pv.ref; tau=pv.tau
    return n,'SHORT high %2.0f%%  timer level %.2f V  %s  peak total %.0f A, seen by fast trip %.0f A of 80 A'%(hi*100,lvl,'TRIPS after %.2f s'%(-tau*math.log(1-(r-.15)/(lvl-.15))) if lvl>r else 'no trip',pk,fm)
J=[]
for nm,vg in(('normal arc 25V',25),('low arc 15V',15),('SHORT 3V',3)):
    for ton in(2e-6,20e-6,2e-4):
        for n in(1,8): J.append(('%s %.0fus on/off %dch'%(nm,ton*1e6,n),dict(ton=ton,per=2*ton,N=8 if ton>1e-4 else 40,n=n,L=.25e-6 if n==1 else .5e-6,vto=4.6,vl0=6.85,samp_until=0,varc=vg)))
if __name__=='__main__':
    with Pool(8) as p:
        for a,b in p.imap(job,J): print('  %-32s'%a,b,flush=True)
