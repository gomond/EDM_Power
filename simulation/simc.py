# concept C: gate switched to a stored level, level trimmed slowly by a gated integrator
import sim as S
from ng import run
P=S.P
def netc(fet='small',L=1e-6,n=8,ton=20e-6,per=40e-6,N=14,varc=25,free=True,blank=8e-6,R5='4.7',vmax=8,CI=1e-7,step=None,Lonly=False):
    base,_,_=S.net(fet=fet,L=L,n=n,free=free,over=dict(R105=R5,R107='DNP',R108='DNP',C105='DNP'))
    drop=('BU2','CX ','RX ','DH ','VH ','DLo','VL ','.model cl','RX2','CX2','BO ','Cin','VOFF','SQ3','Cq3','.model sq','.tran','.end','Vgap','R111','R109','R110','C106','Vpwm')
    o=[l for l in base.split('\n') if not l.startswith(drop) or l.startswith('.ends')]
    el=P('R102',2); sn=P('R102',1); out=P('U102',5)
    o+=['VON on 0 PULSE(0 1 2u 20n 20n %g %g)'%(ton,per),'VSM sm 0 PULSE(0 1 %g 50n 50n %g %g)'%(2e-6+blank,ton-blank-1.5e-7,per),
        'BI 0 vg I=V(sm)*2m*(0.5-(V(%s)-V(%s)))'%(sn,el),'CI vg 0 %g'%CI,'RI vg 0 100meg','.ic v(vg)=4','DIH vg vm cl','VM vm 0 %g'%vmax,'.model cl D(Is=1e-9 N=0.1)',
        'BG gd %s V=V(vg)*V(on)'%el,'RG gd %s 2'%out]
    pts='0 120 1u 120 1.05u 25' + ('' if not step else ' %g 25 %g %g'%(step[0],step[0]+1e-7,step[1]))
    o+=['Vgap g2 0 PWL(%s)'%pts,'.options reltol=1e-3 abstol=1e-8 vntol=1e-5 method=gear itl4=200','.tran 20n %g 0 20n'%(N*per+2e-6),'.end']
    return '\n'.join(o)
def simc(**k):
    per=k.get('per',40e-6); ton=k.get('ton',20e-6); N=k.get('N',14); k['N']=N
    el=P('R102',2); sn=P('R102',1); bus=P('Q102',2)
    d=run(netc(**k),['time',el,sn,bus,'vg','vd3#branch']); T=d['time']; I=[(a-b)/.1 for a,b in zip(d[sn],d[el])]
    a=2e-6+(N-1)*per; w=[i for i in range(len(T)) if a<=T[i]<=a+ton]; tl=[I[i] for i in w if T[i]>a+.8*ton]
    allpk=max(I); w2=[i for i in range(len(T)-1) if a<=T[i]<=a+per-1e-6]
    fall=next((T[i]-a-ton for i in range(len(T)) if T[i]>a+ton and I[i]<.25),None)
    vds=[x-y for x,y in zip(d[bus],d[sn])]
    et=sum(abs(d['vd3#branch'][i]*vds[i])*(T[i+1]-T[i]) for i in w2); eq=sum(max(0,I[i]*vds[i])*(T[i+1]-T[i]) for i in w2)
    fin=sum(tl)/len(tl)
    return dict(T=T,I=I,a=a,fin=fin,ripple=max(tl)-min(tl),peak=max(I[i] for i in w),rise=next((T[i]-a for i in w if I[i]>=.9*fin),None),fall=fall,Etvs=et,Eq=eq,vpk=max(vds[i] for i in w2),vg=d['vg'][-1],allpk=allpk,over=sum(T[i+1]-T[i] for i in w if I[i]>1.1*fin),vds=vds)
