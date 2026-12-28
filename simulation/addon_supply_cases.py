# 2-channel board supply: IGBT-switched 35 V feed, lead inductance, local film + electrolytic capacitors
from multiprocessing import Pool
import revC_model as m
def job(j):
    nm,n,ton,Cf,Ce,esr,k=j; per=2*ton
    kw=dict(fet='ixtp',n=n,L=.5e-6,ton=ton,per=per,N=max(8,int(1.2e-3/per)) if ton<1e-4 else 5,vto=4.6,vl0=6.85,samp_until=0); kw.update(k)
    s,a,t=m.net(**kw); el=m.P('R102',2); src=m.P('D2',2); b=min(n,2)
    L=[]
    for q in s.split('\n'):
        if q.startswith('V33 '): q='V33 vs 0 33.2\nRsup vs vs1 %g\nLsup vs1 vs2 %g\nRsd vs1 vs2 %g\nLbrd vs2 %s %g\nRbd vs2 %s %g\nCf %s cf1 %g\nRcf cf1 0 %g\nCe %s ce1 %g\nRce ce1 0 %g\n.ic v(%s)=33.2 v(cf1)=0 v(ce1)=0'%(n*.02,n*1e-6,n*50,src,b*.3e-6,src,b*50,src,Cf/b,.005*b,src,max(Ce,1e-9)/b,esr*b,src)
        elif q.startswith('Lbus'): q=q.replace('0.4u','%g'%(b*40e-9))
        L.append(q)
    try: d=m.run('\n'.join(L),['time',el,m.P('R102',1),src,'ce1','cf1'])
    except Exception as e: return nm,'NO RESULT '+str(e)[-80:]
    T=d['time']; I=[(x-y)/.1 for x,y in zip(d[m.P('R102',1)],d[el])]; w=[i for i in range(len(T)) if a<=T[i]<=a+t]
    if not w: return nm,'NO RESULT (did not converge)'
    tl=[I[i] for i in w if T[i]>a+.7*t]
    q=[i for i in range(len(T)-1) if a<=T[i]<=a+per]; dt=T[q[-1]+1]-T[q[0]]; rm=lambda c,r:(sum((d[c][i]/r)**2*(T[i+1]-T[i]) for i in q)/dt)**.5*b
    nm+='  | cap ripple per board: elec %.1f A film %.1f A |'%(rm('ce1',esr*b)*1,rm('cf1',.005*b)*1)
    return nm,'rise %s us  peak %.2f A  end of pulse %.2f A (ripple %.2f)  bus %.1f-%.1f V'%(m.us(next((T[i]-a for i in w if I[i]>=4.5),None)),max(I[i] for i in w),sum(tl)/len(tl),max(tl)-min(tl),min(d[src][i] for i in range(len(T)) if T[i]>.6*a),max(d[src]))
J=[('%d channels on, %.0f us'%(n,ton*1e6),n,ton,4.7e-6,1410e-6,.027/3,k) for n in(1,2,8) for ton in(2e-6,5e-6,20e-6,1e-4,4e-4) for k in({},)]+[('%d ch gap shorted, 20 us'%n,n,2e-5,4.7e-6,1410e-6,.027/3,{'varc':3}) for n in(2,8)]
if __name__=='__main__':
    with Pool(8) as p:
        for a,b in p.imap(job,J): print('%-34s'%a,b,flush=True)
