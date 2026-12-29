# Could a Vishay IRFP460 (document 91237 rev B, TO-247) replace the IXTP30N25L2 as Q2? Same channel, same cases, side by side.
# Model fitted by eye to figs 1, 3 and 5: 5 A at VGS 4.6 V typ (IXTP 6.4 V), about 12 S at 5 A (IXTP 5.7 S), Crss table below.
import re,sys
from multiprocessing import Pool
CRSS=[(1,4400),(2,3300),(5,2000),(10,1250),(20,620),(25,350),(30,190),(50,110)]      # V, pF, read off fig 5
FIT=(100,3000,2.6,2300,13.)                                                          # base, a, ta, b, tb
def crss(v): b,a,ta,c,tc=FIT; return b+a*2.718281828**(-v/ta)+c*2.718281828**(-v/tc)
def setup():
    import revC_model as m
    if 'irfp' not in m.FET:
        m.FET['irfp']=dict(Kp=14.5,Cgs=3.85e-9,Cgdmax=2e-12,Cgdmin=1e-12,Cjo=2.9e-9,Rd=.23,crss=True); old=m.net
        def net(**k):
            s,a,t=old(**k)
            if k.get('fet')=='irfp':
                b,A,ta,B,tb=FIT
                def f(q):
                    vd=re.search(r'max\(V\(\S+?,gint\),0\)',q[0])[0]; return re.sub(r"C='.*'","C='%gp+%gp*exp(-%s/%g)+%gp*exp(-%s/%g)'"%(b,A,vd,ta,B,vd,tb),q[0])
                s,n=re.subn(r"^CGD .*$",f,s,flags=re.M); assert n==1; s,n=re.subn('BV=250 IBV=250u','BV=500 IBV=250u',s); assert n==1
            return s,a,t
        m.net=net
    return m
TYP=dict(ixtp=4.6,irfp=3.7); V0=dict(ixtp=6.85,irfp=5.05)
def job(j):
    nm,fet,k=j; m=setup(); k=dict(k); k.setdefault('vto',TYP[fet]); k.setdefault('vl0',V0[fet])
    try: r=m.sim(fet=fet,**k); return nm,fet,m.line(r)
    except Exception as e: return nm,fet,'NO RESULT '+str(e)[-120:].replace('\n',' ')
b=dict(vz=9.1,N=60); lp=2e-6+59*40e-6+10e-6; J=[]
for f in('ixtp','irfp'):
    J+=[(n,f,k) for n,k in [('1 ch, 0.25 uH',{**b,'n':1,'L':.25e-6}),('1 ch, 1 uH',{**b,'n':1}),('8 ch, 0.25 uH',{**b,'L':.25e-6}),('8 ch, 1 uH',b),('8 ch, 2 uH',{**b,'L':2e-6,'hs':15e-6}),
     ('1 ch, short 3 V in pulse',{**b,'n':1,'L':.25e-6,'steps':((lp,3),)}),('8 ch, short 3 V in pulse',{**b,'steps':((lp,3),)}),('8 ch, dirty arc 18 V',{**b,'steps':((lp,18),)}),
     ('8 ch, first pulse after 120 V',{**b,'N':1,'varc':120,'steps':((1e-6,25),)}),('10% current set',{**b,'n':1,'duty':.0767,'N':150,'vl0':V0[f]-1.2}),('2 us pulses',{**b,'n':1,'L':.25e-6,'ton':2e-6,'per':4e-6,'N':200,'samp_until':0}),
     ('high threshold, from cold',{**b,'n':1,'vto':TYP[f]+1.1,'vl0':.5,'N':300}),('low threshold, from cold',{**b,'n':1,'vto':TYP[f]-1.1,'vl0':.5,'N':300}),
     ('low threshold, typical level',{**b,'n':1,'L':.25e-6,'vto':TYP[f]-1.1,'N':60})]]
    J+=[('stuck full on, %s'%('short' if s else '25 V arc'),f,dict(vz=9.1,vl0=9.6,N=4,n=1,samp_until=0,varc=3 if s else 25)) for s in(0,1)]
J+=[('stuck full on, short, D5 6.8 V','irfp',dict(vz=6.8,vl0=7.3,N=4,n=1,samp_until=0,varc=3)),('high threshold, D5 6.8 V','irfp',dict(vz=6.8,n=1,vto=4.8,vl0=.5,N=300))]
# hot chip (RDS(on) doubled) and the real board supply (addon_supply_cases.py) with this transistor
def job2(j):
    m=setup()
    if j[0]=='hot': m.FET['irfp']['Rd']=.5; r=m.line(m.sim(fet='irfp',vto=3.2,vl0=4.6,vz=9.1,**j[2])); m.FET['irfp']['Rd']=.23; return 'hot chip, '+j[1],r
    import addon_supply_cases as a; q=j[1]; return a.job(q[:-1]+({**q[-1],'fet':'irfp','vto':3.7,'vl0':5.05},))
if __name__=='__main__':
    print('Crss fit (V, read, model):',[(v,c,round(crss(v))) for v,c in CRSS])
    with Pool(8) as p: R=p.map(job,J,chunksize=1)
    for n in dict.fromkeys(j[0] for j in J):
        for a,f,s in R:
            if a==n: print('%-34s %-5s %s'%(n,f,s))
    import addon_supply_cases as a
    H=[('hot','1 ch, 1 uH',dict(n=1,N=60)),('hot','8 ch, 1 uH',dict(N=60)),('hot','8 ch, 2 uH',dict(N=60,L=2e-6,hs=15e-6)),('hot','8 ch, 1 uH, 28 V gap',dict(N=60,varc=28))]
    with Pool(8) as p:
        for n,s in p.imap(job2,H+[('sup',q) for q in a.J]): print('%-34s irfp  %s'%(n,s),flush=True)
