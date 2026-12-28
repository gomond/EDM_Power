# Runs the assembled edm_status program against two chained 74HC165 chips (U7 feeds the Pico, U6 feeds U7) for every single input and 2000 random patterns.
import re,sys,random
h=open(sys.argv[1]).read().split('edm_status_program_instructions')[1].split('};')[0]; W=[int(x,16) for x in re.findall(r'0x([0-9a-f]{4}),',h)]; assert len(W)==5
def read(u7,u6): # chip inputs D7..D0 as a byte
    pc=x=isr=0; out=[]; reg=0; clk=1; t=0; start=None
    while len(out)<3:
        w=W[pc]; op=w>>13; side=(w>>11)&3; pl,ck=side&1,side>>1
        if not pl: reg=u7<<8|u6
        elif ck and not clk: reg=reg<<1&0xFFFF
        clk=ck; nx=(pc+1)%5
        if op==7: x=w&31
        elif op==2: isr=(isr<<1|(reg>>15))&0xFFFFFFFF
        elif op==0:
            if x: nx=w&31
            x-=1
        elif op==4: out.append((isr,t)); isr=0
        elif op!=5: raise SystemExit('op')
        t+=1+(w>>8&7); pc=nx
    assert len({o[0] for o in out})==1; return out[-1][0],(out[-1][1]-out[-2][1])*0.1
names={8:'READY',9:'SHORT',10:'TRIP',11:'GAP_LOW'}|{i:'FAULT_%d'%(i+1) for i in range(8)}
for b,n in names.items():
    v,us=read(1<<(b-8),0) if b>7 else read(0,1<<b); assert v==1<<b,(n,hex(v))
for _ in range(2000):
    a,b=random.randrange(16),random.randrange(256); assert read(a,b)[0]==a<<8|b
print('status reader: all 12 inputs land on the right bit, a new reading every %.1f us'%us)
