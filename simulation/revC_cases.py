from multiprocessing import Pool
import json
def job(j):
    try:
        import revC_model as simr; k=dict(j[1]); r=simr.sim(**k); per=k.get('per',40e-6); ton=k.get('longlast') or k.get('ton',20e-6)
        w=[i for i in range(len(r['T'])) if r['a']-1e-6<=r['T'][i]<=r['a']+ton+2e-6]
        return j[0],simr.line(r),[[(r['T'][i]-r['a'])*1e6 for i in w],[r['I'][i] for i in w]]
    except Exception as e: return j[0],'ERR '+str(e)[-300:],None
J=[]
v0={'small':5.53,'big':5.21}
for f in('small','big'):
    for n,L in((1,.25e-6),(1,1e-6),(8,.25e-6),(8,1e-6),(8,2e-6)): J.append(('%s %dch %.2fu'%(f,n,L*1e6),dict(fet=f,n=n,L=L,N=60,vl0=v0[f],hs=15e-6 if L>1.5e-6 else 12e-6)))
lp=2e-6+59*40e-6+10e-6
J+=[('small 1ch .25u Ron 8.4 worst',dict(n=1,L=.25e-6,N=60,vl0=5.53,ron=8.4)),('small 1ch short to 3V',dict(n=1,N=60,vl0=5.53,steps=((lp,3),))),('small 8ch arc to 18V',dict(N=60,vl0=5.53,steps=((lp,18),))),
 ('small 8ch after 120V ignition',dict(N=1,vl0=5.53,varc=120,steps=((1e-6,25),))),
 ('small Vth 3V, start from 0.5V',dict(vto=3,vl0=.5,N=260,n=1)),('small Vth 5V, start from 0.5V',dict(vto=5,vl0=.5,N=260,n=1)),
 ('10% current set',dict(duty=.0767,vl0=4.5,N=150,n=1)),
 ('Q4 HOT 8ch 1u',dict(q4hot=True,N=60,vl0=5.53)),('Q4 HOT 1ch .25u',dict(q4hot=True,N=60,vl0=5.53,n=1,L=.25e-6)),
 ('RUNAWAY level 7.3V 1ch 1u cold',dict(vl0=7.3,N=2,n=1,samp_until=0)),('RUNAWAY 1ch .25u cold',dict(vl0=7.3,N=2,n=1,L=.25e-6,samp_until=0)),('RUNAWAY 1ch 1u hot',dict(vl0=7.3,N=2,n=1,samp_until=0,q4hot=True)),('RUNAWAY big 1ch 1u cold',dict(fet='big',vl0=7.3,N=2,n=1,samp_until=0)),
 ('2us/4us 1ch .25u HOLD',dict(n=1,L=.25e-6,ton=2e-6,per=4e-6,N=60,vl0=5.53,samp_until=0)),('2us/4us 2ch .25u HOLD',dict(n=2,L=.25e-6,ton=2e-6,per=4e-6,N=60,vl0=5.53,samp_until=0)),('2us/4us 1ch .25u trimming',dict(n=1,L=.25e-6,ton=2e-6,per=4e-6,N=400,vl0=5.3,hs=1.3e-6,he=.2e-6)),
 ('trim during OFF blocked by U8',dict(n=1,N=60,vl0=5.53,hs=12e-6,he=-5e-6))]
if __name__=='__main__':
    W={}
    with Pool(8) as p:
        for n,s,w in p.imap(job,J): print('%-31s'%n,s,flush=True); W[n]=w
    json.dump(W,open('wfC.json','w'))
