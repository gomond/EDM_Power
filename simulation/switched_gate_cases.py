from multiprocessing import Pool
import json
def job(j):
    name,k=j
    try:
        import simc,sim
        r=simc.simc(**k); f=1/k.get('per',40e-6)
        w=[i for i in range(len(r['T'])) if r['a']-1e-6<=r['T'][i]<=r['a']+k.get('ton',20e-6)+3e-6]
        wf=[[(r['T'][i]-r['a'])*1e6 for i in w],[r['I'][i] for i in w]]
        return name,'rise90 %s fall %s peak %.2f (>110%% for %sus) final %.2f ripple %.2f VdsPk %.0f D3 %.1fuJ=%.2fW Q2 %.0fuJ=%.0fW Vg %.2f maxever %.2f'%(sim.us(r['rise']),sim.us(r['fall']),r['peak'],sim.us(r['over']),r['fin'],r['ripple'],r['vpk'],r['Etvs']*1e6,r['Etvs']*f,r['Eq']*1e6,r['Eq']*f,r['vg'],r['allpk']),wf
    except Exception as e: return name,'ERR '+str(e)[-300:],None
J=[]; lp=2e-6+39*40e-6+12e-6
for f in('small','big'):
    for n,L in((1,.25e-6),(1,1e-6),(8,.25e-6),(8,.5e-6),(8,1e-6),(8,2e-6)): J.append(('%s %dch L=%.2fu'%(f,n,L*1e6),dict(fet=f,n=n,L=L,N=40)))
    J.append(('%s 1ch 1u short to 3V in pulse'%f,dict(fet=f,n=1,N=40,step=(lp,3))))
    J.append(('%s 8ch 1u arc drops to 18V'%f,dict(fet=f,N=40,step=(lp,18))))
    J.append(('%s 8ch 1u NO freewheel'%f,dict(fet=f,N=40,free=False)))
    for n,L in((1,.25e-6),(8,.1e-6),(8,.25e-6)): J.append(('%s 2us/4us %dch L=%.2fu'%(f,n,L*1e6),dict(fet=f,n=n,L=L,N=150,ton=2e-6,per=4e-6,blank=1.2e-6,CI=1e-8)))
    J.append(('%s 2us/4us 8ch .25u NO freewheel'%f,dict(fet=f,n=8,L=.25e-6,N=150,ton=2e-6,per=4e-6,blank=1.2e-6,CI=1e-8,free=False)))
if __name__=='__main__':
    W={}
    with Pool(6) as p:
        for n,s,w in p.imap(job,J): print('%-36s'%n,s,flush=True); W[n]=w
    import sim
    for nm,n in(('B1',1),('B8',8)):
        r=sim.sim(n=n,ton=20e-6,tend=25e-6); W[nm]=[[(t-r['t1'])*1e6 for t in r['T']],r['I']]
    json.dump(W,open('wf.json','w'))
