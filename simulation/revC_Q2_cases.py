from multiprocessing import Pool
def job(j):
    import revC_model as m
    try: return j[0],m.line(m.sim(fet='ixtp',**j[1]))
    except Exception as e: return j[0],'ERR '+str(e)[-250:]
J=[]
for vz in(6.8,9.1):
    for vt in(3.5,4.6,5.7): J.append(('D5 %.1f start-up, Vt_eff %.1f'%(vz,vt),dict(vz=vz,vto=vt,vl0=.5,N=300,n=1)))
b=dict(vz=9.1,vto=4.6,vl0=6.85,N=60); lp=2e-6+59*40e-6+10e-6
J+=[('1ch .25u',{**b,'n':1,'L':.25e-6}),('1ch 1u',{**b,'n':1}),('8ch .25u',{**b,'L':.25e-6}),('8ch 1u',b),('8ch 2u',{**b,'L':2e-6,'hs':15e-6}),
 ('1ch .25u Ron 8.4',{**b,'n':1,'L':.25e-6,'ron':8.4}),('1ch short 3V',{**b,'n':1,'steps':((lp,3),)}),('1ch .25u short 3V',{**b,'n':1,'L':.25e-6,'steps':((lp,3),)}),('8ch short 3V',{**b,'steps':((lp,3),)}),('8ch arc 18V',{**b,'steps':((lp,18),)}),
 ('8ch after ignition 120V',{**b,'N':1,'varc':120,'steps':((1e-6,25),)}),('10% set',{**b,'n':1,'duty':.0767,'vl0':5.3,'N':150}),('100% set, Vt 5.7',{**b,'n':1,'duty':1,'vto':5.7,'vl0':8.2,'N':150}),('8ch 1u Q4 hot',{**b,'q4hot':True}),
 ('2us/4us 1ch .25u hold',{**b,'n':1,'L':.25e-6,'ton':2e-6,'per':4e-6,'N':200,'samp_until':0})]
for vt in(3.5,4.6):
    for hot in(0,1):
        for sh in(0,1): J.append(('runaway 9.6V Vt %.1f %s%s'%(vt,'hot' if hot else 'cold',' SHORT' if sh else ''),dict(vz=9.1,vto=vt,vl0=9.6,N=4,n=1,samp_until=0,q4hot=bool(hot),varc=3 if sh else 25)))
if __name__=='__main__':
    with Pool(8) as p:
        for n,s in p.imap(job,J): print('%-32s'%n,s,flush=True)
