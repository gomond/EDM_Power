from sim import *
import itertools,sys
SC=[(1,.25e-6),(1,1e-6),(8,.25e-6),(8,1e-6)]
def ev(f,**k):
    w=[]
    for n,L in SC:
        r=sim(fet=f,n=n,L=L,ton=20e-6,tend=22.5e-6,**k); w.append((r['ripple'],r['peak'],r['settle'],r['rise']))
        if w[-1][0]>1.5: return None
    return w
f=sys.argv[1]; R=[]
for R5,C5,rz,(g,sr,il),r7 in itertools.product(('1','4.7','10'),('47p','100p','220p','470p','1n'),(0,150,470,1000,2200),((50e6,1e8,.1),(100e6,4e8,.5)),('1k',)):
    try: w=ev(f,rz=rz,gbw=g,sr=sr,ilim=il,over=dict(R105=R5,C105=C5,R107=r7))
    except Exception: continue
    if w: R.append((sum(x[0] for x in w)*3+sum(max(0,x[1]-5.1) for x in w)+sum((x[2] or 25e-6)*1e6 for x in w)*.15,(R5,C5,rz,'%dM/%.1fA'%(g/1e6,il)),w))
R.sort(key=lambda r:r[0]); print(f,len(R),'candidates; columns 1ch.25u 1ch1u 8ch.25u 8ch1u: ripple/peak/settle/rise')
for s,c,w in R[:9]: print('%.2f'%s,c,' | '.join('%.2f %.2f %s %s'%(a,b,us(x),us(y)) for a,b,x,y in w))
