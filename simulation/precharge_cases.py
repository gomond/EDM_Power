# Main board precharge: K902 + PTC, then Q903. Generic behavioural parts; PTC thermal model is assumed.
import ng
from multiprocessing import Pool
def net(nb,rshort=None,ramp=.02,vs=35,rsrc=.05,csrc=10e-3,load=0,tstop=1.2,heat=.8,tshort=0,tl=0.6,fire=0):
    n=['* precharge','.options method=gear reltol=1e-3 itl4=200',
    'Vs s 0 pwl(0 0 %g %g)'%(ramp,vs),'Rs s in0 %g'%rsrc,'Cs in0 csx %g ic=0'%csrc,'Rcs csx 0 0.02','Ls in0 in 1u','Rls in0 in 5',
    # K902 closes 8 ms after RESET (t=0.1 s)
    'Vk k 0 pwl(0 0 0.108 0 0.1081 1)','Sk in p k 0 swk','.model swk sw(vt=.5 vh=.1 ron=.05 roff=1e8)','Vip p pp 0',
    # PTC: 22R cold, rises x10 per 15 C above 105 C; heat capacity in J/C, 12 mW/C to air
    'Bpt pp b i=v(pp,b)/(22*(1+10**(min((v(tc)-120)/15,4))))','Bh 0 tc i=v(pp,b)*i(vip)','Ct tc 0 %g ic=25'%heat,'Rt tc ta %g'%(1/.012),'Vta ta 0 25',
    'Vrun run 0 pwl(0 0 0.1 0 0.1001 3.3)',
    'R939 b a 100k','R940 a 0 10k','C912 a 0 10n','R941 a ok 100k','R942 in f 100k','R943 f 0 7.87k','C913 f 0 10n','Vref ref 0 1.594',
    'R944 run ok 1k','B1 ok 0 i=v(ok)*0.05*(0.5-0.5*tanh((v(a)-v(f))/1m))','B2 ok 0 i=v(ok)*0.05*(0.5-0.5*tanh((v(f)-v(ref))/1m))','Cok ok 0 100p',
    'R937 ok 0 6.4k','Rg ok g 1k','Cg g 0 1n','Bq in q i=max(v(in,q)-0.9,0)/0.012*(0.5+0.5*tanh((v(g)-1.2)/0.1))','Viq q b 0','Rq in b 1meg']
    for i in range(nb): n+=['Lb%d b b%d 0.3u'%(i,i),'Rb%d b b%d 3'%(i,i),'Re%d b%d e%d 0.009'%(i,i,i),'Ce%d e%d 0 1410u ic=0'%(i,i),'Rl%d b%d 0 4.7k'%(i,i)]
    n+=['Rbx b 0 100k']
    if rshort: n+=['Vsh sh 0 pwl(0 0 %g 0 %g 1)'%(tshort,tshort+1e-6),'Ssh b0 0 sh 0 sws','.model sws sw(vt=.5 vh=.1 ron=%g roff=1e8)'%rshort]
    if load: n+=['Il b 0 pwl(0 0 %g 0 %g %g)'%(tl,tl+1e-3,load)]
    if fire: n+=['Vsq sq 0 pulse(0 1 0 1u 1u 200u 400u)','Bfire b 0 i=40*v(sq)*(0.5+0.5*tanh((v(ok)-1.65)/0.05))*(v(b)>5?1:0)']
    return '\n'.join(n+['.tran 20u %g 0 20u uic'%tstop,'.end'])
def job(j):
    nm,kw=j
    try: d=ng.run(net(**kw),['time','b','in','ok','tc','i(vip)','i(viq)'])
    except Exception as e: return nm,'NO RESULT '+str(e)[-120:]
    T=d['time']; on=[t for t,o in zip(T,d['ok']) if o>1.65]
    i0=next((i for i,o in enumerate(d['ok']) if o>1.65),None); k=[t for t,x,y in zip(T,d['ok'],d['ok'][1:]) if (x>1.65)!=(y>1.65)]
    return nm,('Q903 on %.0f ms after RESET, boards at %.1f V, '%((T[i0]-.1)*1e3,d['b'][i0]) if i0 else 'Q903 STAYS OFF, ')+'peak Q903 %.0f A, peak PTC %.2f A, PTC max %.0f C, end: boards %.1f V PTC %.2f A, READY changes %d, finished %s'%(max(d['i(viq)']),max(d['i(vip)']),max(d['tc']),d['b'][-1],d['i(vip)'][-1],len(k),T[-1]>=.99*kw.get('tstop',1.2))
J=[('4 boards',dict(nb=4)),('1 board',dict(nb=1)),('no boards',dict(nb=0)),('4 boards, 30 V supply',dict(nb=4,vs=30)),('4 boards, 40 V supply',dict(nb=4,vs=40)),('supply takes 0.5 s to rise',dict(nb=4,ramp=.6,tstop=1.5)),
('stiff supply (10 mohm, 40 mF)',dict(nb=4,rsrc=.01,csrc=40e-3)),
('one board shorted',dict(nb=4,rshort=.05,tstop=20)),('one board leaky 100 ohm',dict(nb=4,rshort=100,tstop=20)),('one board leaky 220 ohm',dict(nb=4,rshort=220,tstop=6)),('small PTC (0.3 J/C)',dict(nb=4,heat=.3)),
('controller fires all the time, 40 A',dict(nb=4,fire=1)),('same, weak 33 V supply',dict(nb=4,fire=1,vs=33,rsrc=.1))]
if __name__=='__main__':
    with Pool(6) as p:
        for a,b in p.imap(job,J): print('%-36s'%a,b,flush=True)
