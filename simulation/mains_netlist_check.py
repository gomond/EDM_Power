# Checks mains.net pin by pin, and that every plug to another board matches that board's own netlist.
import re,sys
def nets(f):
    t=open(f,encoding='utf8').read(); t=t[t.index('(nets'):]; o={}
    for m in re.split(r'\(net\s+\(code',t)[1:]: o[re.search(r'\(name "([^"]*)"',m)[1]]=frozenset(f'{a}.{b}' for a,b in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"',m))
    return o
d=sys.argv[1:]; N=nets(d[0]); got=set(N.values())
E=['P1.1 CB1.1','P1.2 CB1.2','CB1.3 RT1.1 PS5.1','CB1.4 K1.24 PS5.2','RT1.2 K1.14','K1.13 PS1.1 PS2.1 PS3.1 PS4.1','K1.23 PS1.2 PS2.2 PS3.2 PS4.2','P1.3 PS1.3 PS2.3 PS3.3 PS4.3 PS5.3 J4.1',
'PS1.7 R1.1','R1.2 C1.1 C2.1 C3.1 R2.1 R3.1 J1.1','PS1.4 C1.2 C2.2 C3.2 R2.2 D6.1 J1.2','R3.2 D6.2','PS2.5 D1.1 J2.1','PS2.4 D1.2 PS3.5 D2.1','PS3.4 D2.2 PS4.5 D3.1','PS4.4 D3.2 J2.2',
'PS5.5 F1.1 J3.1','PS5.4 J3.2 M1.2 K1.A2 D4.2','F1.2 M1.1 SW1.3','SW1.4 J902.2','J902.1 K1.A1 D4.1','J901.1 SW1.1','SW1.2 SW2.1','SW2.2 SW3.1','SW3.2 SW4.1','SW4.2 J901.2']
bad=0; norm=lambda s:frozenset(re.sub(r'^(R\d|RT1|F1)\.\d$',r'\1.*',p) for p in s); g=sorted(map(sorted,map(norm,got))); e=sorted(map(sorted,(norm(x.split()) for x in E)))
for x in e:
    if x not in g: bad+=1; print('MISSING',x)
for x in g:
    if x not in e: bad+=1; print('EXTRA',x)
def at(f,p): return next((k,v) for k,v in nets(f).items() if p in v)
for f,p,w in((d[1],'J1.1','+33V_IN'),(d[1],'J1.2','GND'),(d[1],'J2.2','WORK'),(d[1],'J901.1','+12V'),(d[1],'J901.2','LOOP'),(d[1],'J902.1','CONT_A'),(d[1],'J902.2','CONT_B'),(d[2],'J2.1','+120V'),(d[2],'J2.2','0VP'),(d[3],'J1.1','F1.1'),(d[3],'J1.2','GND')):
    k,v=at(f,p); ok=k.endswith(w) or w in v; bad+=not ok; print('ok  ' if ok else 'BAD ',f,p,k)
print('ALL MATCH' if not bad else f'{bad} PROBLEMS')
