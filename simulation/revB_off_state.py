import sim
from ng import run
el,sn,gt=sim.P('R102',2),sim.P('R102',1),sim.P('Q102',1)
for R8 in('100k','DNP'):
  for vos in(0,.005,.02,.04):
    s,_,_=sim.net(vos=vos,over=dict(R108=R8),varc=25,ton=1e-6)
    s=s.replace('0 120 1e-06 120 1.05e-06 25','0 25 1 25').replace('PULSE(5 0 2e-06 5n 5n 1e-06 1)','5')
    import re; s=re.sub(r'\.tran.*','.tran 1u 2m 0 1u',s)
    d=run(s,['time',el,sn,gt]); print('off-state R8=%s Vos=%.0fmV gate=%.2fV I=%.3fA'%(R8,vos*1e3,d[gt][-1]-d[sn][-1],(d[sn][-1]-d[el][-1])/.1))
