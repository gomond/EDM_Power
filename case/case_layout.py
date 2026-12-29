# Case layout, Rev B: Q102 and Q202 are TO-247 (design notes section 33). One list of parts -> checks, drawings and drill table.
#   python case_layout.py          checks, then writes case_layout.html (two A3 sheets) and case_drill_plate.csv
# mm. x = right, y = up, z = from the mounting plate towards the door. Origin: bottom left corner of the 549 x 549 plate.
import sys,os,csv,itertools
PLATE=549; WALL=-24,573; DOOR=230            # inside walls; plate to door (250 mm deep case; calculated from the 200 mm deep drawing: CONFIRM)
P=[]                                         # name, x,y,z, w,h,d, kind, group
def add(n,x,y,z,w,h,d,kind,grp=''): P.append(dict(n=n,x=x,y=y,z=z,w=w,h=h,d=d,k=kind,g=grp))
ZF=6+49                                      # heatsink face: 6 mm air gap + 49 mm heatsink
# --- air tunnel, bottom to top
for n,x in(('Fan 1',30),('Fan 2',175),('Fan 3',385)): add(n,x,-24,11,120,25,120,'fan')
HX=(14,171); HW=148.5; ROW=(95,180,265); GX=(6.5,48.5,90.5,132.5)      # GX: fin gaps used for screws, from the left edge of a half
SCREW=14.5                                    # clamp screws: height above the board
BX=20.5; BY=24                               # board edge on a half heatsink: left end, and underside of the board
for r in(0,1):
    for c in(0,1):
        b=2*r+c+1; add(f'Heatsink half {b}',HX[c],ROW[r],6,HW,75,49,'live',f'B{b}')
        add(f'Board {b}',HX[c]+BX,ROW[r]+BY,ZF,100,1.6,100,'live',f'B{b}')
        add(f'Board {b} parts',HX[c]+BX,ROW[r]+BY+1.6,ZF,100,26,100,'live',f'B{b}')
        add(f'Board {b} wires',HX[c]+BX+8,ROW[r]+BY+1.6,ZF+100,52,14,25,'live',f'B{b}')
add('Heatsink C (earthed)',16.7,ROW[2],6,300,75,49,'metal','C')
add('IGBT module CM200DY-12H',105,270,ZF,110,64,45,'part','C'); add('R1 0R1 100W',222,277,ZF,90,50,26,'part','C')
add('75R 50W',25,277,ZF,60,50,20,'part','C'); add('SW4 90C',88,295,ZF,14,24,15,'part','C')
add('Side panel L (3 mm plastic)',8,-20,0,3,570,205,'plastic'); add('Side panel R (3 mm plastic)',322.5,-20,0,3,570,205,'plastic')
add('Tray (3 mm plastic)',11,343,56,311.5,206,3,'plastic')
ZT=59+10
add('MAIN board',15,352,ZT,160.1,100.1,45,'pcb'); add('IGNITION',15,460,ZT,100.1,80.1,35,'pcb'); add('CONTROL',121,460,ZT,100.1,81,35,'pcb')
add('C1 C2 C3',185,356,59,117,38,58,'part'); add('1 m lead pair, coiled',226,455,59,93,90,40,'part')
# --- right-hand lane
add('PS1 36 V LRS-600N2-36',332,65,0,124,225,41,'metal'); add('PS2 48 V',462,65,0,82,99,30,'metal'); add('PS3 48 V',462,174,0,82,99,30,'metal'); add('PS4 24 V',462,283,0,82,99,30,'metal')
add('PS5 12 V LRS-75-12',340,330,0,97,99,30,'metal'); add('K1 relay',462,395,0,70,55,80,'mains'); add('RT1',470,480,20,40,40,20,'mains'); add('Mains and DC terminals',340,445,0,105,45,50,'mains'); add('F1, D4',340,505,0,60,30,40,'part')
add('E-stop and lamp on door',445,405,DOOR-62,80,40,62,'part')
R={p['n']:p for p in P}
# ------------------------------------------------------------------ checks
bad=0
def ck(ok,t):
    global bad; bad+=not ok; print(('ok   ' if ok else 'FAIL ')+t)
def gap(a,b):                                # smallest distance between two boxes, 0 if they touch or overlap
    s=0
    for p,l in(('x','w'),('y','h'),('z','d')): s+=max(a[p]-b[p]-b[l],b[p]-a[p]-a[l],0)**2
    return s**.5
def over(a,b): return all(a[p]<b[p]+b[l]-1e-6 and b[p]<a[p]+a[l]-1e-6 for p,l in(('x','w'),('y','h'),('z','d')))
hits=[(a['n'],b['n']) for a,b in itertools.combinations(P,2) if over(a,b)]; ck(not hits,f'no two parts overlap ({len(P)} parts) {hits}')
out=[p['n'] for p in P if p['x']<WALL[0] or p['x']+p['w']>WALL[1] or p['y']<WALL[0] or p['y']+p['h']>WALL[1] or p['z']<0 or p['z']+p['d']>DOOR]; ck(not out,f'everything is inside the case {out}')
off=[p['n'] for p in P if p['k'] not in('fan','plastic') and p['z']==0 and (p['x']<0 or p['y']<0 or p['x']+p['w']>PLATE or p['y']+p['h']>PLATE)]; ck(not off,f'parts screwed to the plate are on the plate {off}')
live=[p for p in P if p['k']=='live']; other=[p for p in P if p['k'] in('metal','mains','pcb') or p['g']=='C' or p['k']=='fan']
m=min((gap(a,b),a['n'],b['n']) for a in live for b in other); ck(m[0]>=10,f'live heatsinks and boards to earthed or other parts: {m[0]:.1f} mm ({m[1]} to {m[2]}), 10 wanted')
m=min(p['z'] for p in live); ck(m>=6,f'live heatsinks to the steel plate: {m} mm of air, plus the 1 mm plastic sheet under them')
m=min((gap(a,b),a['n'],b['n']) for a in live for b in live if a['g']!=b['g']); ck(m[0]>=8,f'one board (and its heatsink) to the next: {m[0]:.1f} mm ({m[1]} to {m[2]})')
m=DOOR-max(p['z']+p['d'] for p in live); ck(m>=30,f'live wires to the door: {m} mm, with the 3 mm cover sheet between')
mains=[p for p in P if p['k']=='mains']; low=[p for p in P if p['k'] in('pcb','live')]; m=min((gap(a,b),a['n'],b['n']) for a in mains for b in low); ck(m[0]>=50,f'mains parts to the circuit boards: {m[0]:.0f} mm ({m[1]} to {m[2]}), with a plastic panel between')
for n in('PS1 36 V LRS-600N2-36',):
    a=R[n]; e=[b['n'] for b in P if b is not a and b['k']!='plastic' and b['x']<a['x']+a['w'] and a['x']<b['x']+b['w'] and b['z']<a['z']+a['d'] and (0<=b['y']-a['y']-a['h']<40 or 0<=a['y']-b['y']-b['h']<40)]; ck(not e,f'{n}: 40 mm clear at both ends for its own fan {e}')
# straight screwdriver path to the two clamp screws of each board: along z, above the parts of that board (heights above the board from KiCad models and data sheets)
TALL=[('D103',5,23.4,5.6),('R102',24.3,33.8,9),('C1-C4',36.5,63.6,27),('D203',71,89.4,5.6),('R202',90.3,99.8,9),('U103',20.8,27.5,11),('F1',38.1,45.4,16),('J2',42,58.3,12),('U203',86.8,93.5,11)]   # J1 and its plug: unplug first
for g in GX[1:3]:
    x=g-BX; b=[t[0] for t in TALL if t[1]-3.5<x<t[2]+3.5 and t[3]>SCREW-3.5]; ck(not b,f'clamp screw at {x:.0f} mm along the board: straight path for a 7 mm wide driver {b}')
DEV=dict(Q102=17,D2=42,D6=56,Q202=83); HALF=dict(Q102=7.94,D2=5.3,D6=5.3,Q202=7.94)      # half widths: TO-247 15.87 max, TO-220 10.6
ck(all(abs(g-BX-d)>=HALF[n]+1.7 for g in GX[1:3] for n,d in DEV.items()),'clamp screws pass between the transistors')
s1=(42-28)/(42-17); ck(.45<=s1<=.65,f'each clamp screw presses both its devices: Q2 gets {100*s1:.0f}% and the diode {100-100*s1:.0f}%')
QB=(4.0,24.8); HEEL=(27,73,21,26)            # TO-247 body above the board (shoulder 4.1 + body 20.5, Vishay 91360); heel strip: along the board, heights
ck(HEEL[0]-(17+7.94)>=1.5 and (83-7.94)-HEEL[1]>=1.5,f'heel strip ({HEEL[1]-HEEL[0]} mm long) fits between the two TO-247 bodies')
ck(QB[0]+3<SCREW<QB[1]-3,'clamp screw height is well inside the TO-247 bodies, so the bar sits flat on them')
ck(abs(5.02-(4.5+.5))<.1,'0.5 mm extra silicone on D2 and D6 (4.5 mm thick) brings them level with the TO-247s (5.0 mm) and the 5 mm heel')
NTCX=83+15; ck(NTCX-4>83+7.94+2 and abs(NTCX+BX-GX[3])>=5+3+4,'NTC, 15 mm from the centre of Q202, clears its body and the spacer screw')
ck(9.5<SCREW<21,f'clamp screw is between what the bar presses on (diode bodies, up to 13 mm) and its heel strip (from 21 mm): diode bodies get {100*(23.5-SCREW)/(23.5-9.5):.0f}% of the force')
ck(all(abs((g-GX[0])/10.5-round((g-GX[0])/10.5))<1e-6 for g in GX),'all heatsink holes fall in the same place between fins (10.5 mm fin spacing)')
ck(all(p['x']+p['w']/2 in(90,235,445) and p['z']>=11 and p['z']+p['d']<=131 for p in P if p['k']=='fan') and 30>=9.5 and 505<=539.5,"fans sit over the case's bottom opening (530 x 120 mm on the 200 mm deep version)")
w=R['C1 C2 C3']; mb=R['MAIN board']; j1=(mb['x']+160-9.1,mb['y']+51); ck(j1[0]<w['x'] and w['y']-45<j1[1],f'main board J1 faces the capacitors')
q=(mb['x']+160-35,mb['y']+9); i=R['IGBT module CM200DY-12H']; ck(i['x']<=q[0]<=i['x']+i['w'] and q[1]-i['y']-i['h']<40,f'IGBT terminals are {q[1]-i["y"]-i["h"]:.0f} mm from their bolts on the main board')
# holes in the mounting plate
H=[]
for r in(0,1):
    for c in(0,1): H+=[(HX[c]+g,ROW[r]+y,3.4,f'nylon spacer, heatsink half {2*r+c+1}') for g in(GX[0],GX[3]) for y in(8,67)]
H+=[(16.7+g,ROW[2]+y,3.4,'metal spacer, heatsink C') for g in(6.5,6.5+27*10.5) for y in(8,67)]
for x in(19,314.5): H+=[(x,y,4.2,'angle for side panel, inside the tunnel') for y in(40,360,530)]
H+=[(530,25,6.5,'M6 earth stud for the plate')]
under=lambda h:[p['n'] for p in P if p['z']<=6 and p['k'] not in('fan','plastic') and p['x']-5<h[0]<p['x']+p['w']+5 and p['y']-5<h[1]<p['y']+p['h']+5 and 'spacer' not in h[3]]
b=[h for h in H if not(10<=h[0]<=PLATE-10 and 10<=h[1]<=PLATE-10) or under(h)]; ck(not b,f'{len(H)} plate holes: at least 10 mm from the edge, none hidden under another part {b}')
print('ALL OK' if not bad else f'{bad} PROBLEMS')
if __name__!='__main__' or 'check' in sys.argv: sys.exit(bad>0)
# ------------------------------------------------------------------ drill table, plate
os.chdir(os.path.dirname(os.path.abspath(__file__)))
with open('case_drill_plate.csv','w',newline='') as f:
    c=csv.writer(f); c.writerow(['x mm from left','y mm from bottom','hole dia mm','for']); c.writerows([(round(a,1),round(b,1),d,n) for a,b,d,n in H])
# ------------------------------------------------------------------ drawing
COL=dict(live='#f6c9c4',metal='#d5dae0',plastic='#cfe6f5',pcb='#cfe8cf',part='#f3e3b8',mains='#e3cdea',fan='#dfe3e6')
def esc(s): return s.replace('&','&amp;').replace('<','&lt;')
def rect(x,y,w,h,f,s='#333',sw=.25,ex=''): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{f}" stroke="{s}" stroke-width="{sw}" {ex}/>'
def text(x,y,t,sz=2.6,a='middle',w='normal',rot=0,c='#111'): return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{a}" font-weight="{w}" fill="{c}"'+(f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else '')+f'>{esc(t)}</text>'
def line(a,b,c,d,s='#333',w=.25,ex=''): return f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="{s}" stroke-width="{w}" {ex}/>'
def arrow(a,b,c,d,s='#0a66b8',w=.9): return line(a,b,c,d,s,w,'marker-end="url(#ar)"')
def dim(a,b,c,d,t,off=1.2):
    v=abs(a-c)<.01; o=line(a,b,c,d,'#555',.18,'marker-start="url(#dm)" marker-end="url(#dm)"')
    return o+(text(a-off,(b+d)/2,t,2.4,rot=-90) if v else text((a+c)/2,b-off,t,2.4))
DEFS='<defs><marker id="ar" markerWidth="4" markerHeight="4" refX="3" refY="2" orient="auto"><path d="M0,0 L4,2 L0,4 z" fill="#0a66b8"/></marker><marker id="dm" markerWidth="5" markerHeight="5" refX="4.6" refY="2.5" orient="auto-start-reverse"><path d="M0,1 L5,2.5 L0,4 z" fill="#555"/></marker></defs>'
def sheet(b,t): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" width="420mm" height="297mm" font-family="Arial">{DEFS}{rect(5,5,410,287,"none","#333",.4)}{b}{line(5,284,415,284)}{text(8,289.5,t,3.6,"start","bold")}{text(412,289.5,"EDM supply, case layout Rev B, 2026-12-29. Not built. All mm.",3,"end")}</svg>'
def front():
    k=1/2.5; ox,oy=22,262; X=lambda x:ox+(x+24)*k; Y=lambda y:oy-(y+24)*k; o=''
    o+=rect(X(-24),Y(573),597*k,597*k,'#fafafa','#222',.7)+rect(X(0),Y(549),549*k,549*k,'#f0f0f0','#888',.2)
    o+=rect(X(11),Y(549),311.5*k,570*k,'#eaf4fb','none',0)
    for p in sorted((p for p in P if 'parts' not in p['n'] and 'wires' not in p['n']),key=lambda p:p['z']+p['d']):
        if p['n'].startswith('Tray') or p['n'].startswith('E-stop'): continue
        o+=rect(X(p['x']),Y(p['y']+p['h']),p['w']*k,p['h']*k,COL[p['k']],'#b03024' if p['k']=='live' else '#333',.35 if p['k']=='live' else .25)
    for p in P:
        if 'parts' in p['n']: o+=rect(X(p['x']),Y(p['y']+p['h']),p['w']*k,p['h']*k,'none','#b03024',.25,'stroke-dasharray="1 .7"')
        if p['n'].startswith('E-stop'): o+=rect(X(p['x']),Y(p['y']+p['h']),p['w']*k,p['h']*k,'none','#c00',.4,'stroke-dasharray="1.5 1"')+text(X(p['x']+40),Y(p['y']+17),'E-stop on door',2.1,c='#c00')
    lab=lambda n,t,dy=0,sz=2.5,rot=0:text(X(R[n]['x']+R[n]['w']/2),Y(R[n]['y']+R[n]['h']/2)+.9+dy,t,sz,rot=rot)
    for n in('Fan 1','Fan 2','Fan 3'): o+=lab(n,n)
    for b in(1,2,3,4): p=R[f'Heatsink half {b}']; o+=text(X(p['x']+p['w']/2),Y(p['y']+7),f'Board {b} on its own half heatsink. LIVE',2.1,w='bold',c='#a01810')
    o+=lab('MAIN board','MAIN (turned 180 deg)',4)+lab('IGNITION','IGNITION',-1)+text(X(65),Y(488),'(turned 180 deg)',2.1)+lab('CONTROL','CONTROL')+lab('C1 C2 C3','C1 C2 C3')+lab('1 m lead pair, coiled','1 m + 1 m',-1.5,2.2)+lab('1 m lead pair, coiled','lead pair to J1,',1.3,2.2)+lab('1 m lead pair, coiled','coiled',4.1,2.2)
    o+=lab('IGBT module CM200DY-12H','IGBT Q903')+lab('R1 0R1 100W','R1')+lab('75R 50W','75R')+lab('SW4 90C','SW4',0,1.7,-90)
    o+=lab('PS1 36 V LRS-600N2-36','PS1  36 V')+lab('PS2 48 V','PS2 48 V')+lab('PS3 48 V','PS3 48 V')+lab('PS4 24 V','PS4 24 V')+lab('PS5 12 V LRS-75-12','PS5 12 V')+lab('K1 relay','K1',-3)+lab('RT1','RT1')+lab('Mains and DC terminals','Terminals')+lab('F1, D4','F1 D4',0,2.2)
    m=lambda bx,by:(15+160-bx,352+by)
    for n,bx,by,w,h in(('J2',150,24,12,30),('J1',9.1,51,12,30),('C E G',35.5,9.5,46,14),('J21-J24',93.5,12.3,66,10),('J11-J14',80.7,94,86,9)): x,y=m(bx,by); o+=rect(X(x-w/2),Y(y+h/2),w*k,h*k,'#fff','#333',.2)+text(X(x),Y(y)+.7,n,1.9)
    o+=rect(X(15+3),Y(460+38),10*k,28*k,'#fff','#333',.2)+text(X(23),Y(480),'J4 J3',1.6,rot=-90)
    for x in(90,235): o+=arrow(X(x),Y(-55),X(x),Y(-28))+arrow(X(x),Y(25),X(x),Y(75))+arrow(X(x),Y(553),X(x),Y(595))
    o+=arrow(X(445),Y(-55),X(445),Y(-28))+arrow(X(445),Y(12),X(445),Y(52))+arrow(X(535),Y(530),X(592),Y(530))
    for i in range(6): o+=rect(X(25+i*49),Y(575),50*k*.8,1.6,'#fff','#0a66b8',.3)
    o+=rect(X(571),Y(565),1.8,110*k,'#fff','#0a66b8',.3)
    o+=rect(X(573),Y(400),16,40,'#e3cdea','#333',.3)+text(X(573)+8,Y(400)+16,'CB1',2.4)+text(X(573)+8,Y(400)+20,'outside,',2)+text(X(573)+8,Y(400)+23.5,'mains in',2)
    o+=line(X(-24),Y(372),X(-24)-9,Y(372),'#a01810',1)+line(X(-24),Y(382),X(-24)-9,Y(382),'#333',1)+text(X(-24)-1.5,Y(396),'to work,',2,'end')+text(X(-24)-1.5,Y(360)+1,'electrode',2,'end')
    o+=dim(X(0),Y(-24)+13,X(549),Y(-24)+13,'')+text(X(120),Y(-24)+16.5,'mounting plate 549 x 549',2.4)
    return o+text(X(400),13,'Front, door open (scale 1:2.5)',4,w='bold')
def side():
    k=1/2.5; ox,oy=305,262; Z=lambda z:ox+z*k; Y=lambda y:oy-(y+24)*k; o=''
    o+=rect(Z(-15),Y(573),245*k,597*k,'#fafafa','#222',.7)+rect(Z(-2),Y(549),2*k,549*k,'#888')
    o+=f'<path d="M{Z(131):.1f},{Y(1):.1f} L{Z(57):.1f},{Y(93):.1f}" stroke="#2b7bb9" stroke-width=".8"/>'
    for p in P:
        if p['x']>170 and p['n']!='Tray (3 mm plastic)' or p['k']=='plastic' and 'Tray' not in p['n'] or p['n'] in('CONTROL',): continue
        o+=rect(Z(p['z']),Y(p['y']+p['h']),p['d']*k,p['h']*k,COL[p['k']],'#b03024' if p['k']=='live' else '#333',.25)
    for r in(0,1): y=ROW[r]+BY+1.6; o+=rect(Z(ZF),Y(y+24.6),5*k,20.5*k,'#333')+rect(Z(ZF+5),Y(y+26),6*k,20*k,'#9aa')+rect(Z(148),Y(ROW[r]+BY),14*k,14*k,'none','#2b7bb9',.5)
    o+=line(Z(200),Y(90),Z(200),Y(345),'#2b7bb9',1)+text(Z(207),Y(215),'plastic cover: LIVE 120 V',2.3,rot=-90,c='#a01810')
    for y0,y1 in((-55,-26),(30,88),(345,440),(552,592)): o+=arrow(Z(70 if y0<0 else 32),Y(y0),Z(70 if y0<0 else 32),Y(y1))
    for n,z,y,t in(('',95,-15,'fan'),('',32,130,'A'),('',32,215,'B'),('',32,300,'C'),('',92,400,'MAIN'),('',88,497,'IGN'),('',78,300,'IGBT')): o+=text(Z(z),Y(y),t,2.5)
    o+=text(Z(112),Y(130),'Board',2.4)+text(Z(112),Y(215),'Board',2.4)+text(Z(60),Y(350)-.6,'',2)+text(Z(100),Y(545)-4,'tray',2.1)
    o+=dim(Z(0),Y(-24)+13,Z(230),Y(-24)+13,'230 plate to door (confirm)')+dim(Z(0),Y(60),Z(55),Y(60),'55')+dim(Z(55),Y(60),Z(155),Y(60),'100')
    return o+text(Z(140),13,'From the left, cut through boards 1 and 3',4,w='bold')
NOTE1=['Pink = live, up to 120 V.  Light blue = plastic.  Blue arrows = air.','Case: Nonstone FT606025, 600 x 600 x 250 mm, steel, earthed.']
s1=front()+side()+''.join(text(196,282.3-3.6*(1-i),t,2.6,'start') for i,t in enumerate(NOTE1))
# sheet 2: one half heatsink with its board, 1:1, and the end view
def module():
    o=''; ox,oy=22,122; X=lambda x:ox+x; Y=lambda y:oy-y
    o+=text(ox+74,16,'One half heatsink seen from the board side (scale 1:1)',4,w='bold')
    o+=rect(X(0),Y(75),HW,75,'#f6c9c4','#b03024',.4)
    for i in range(15): o+=rect(X(.0+i*10.5),Y(75),2.5,75,'none','#c99',.15,'stroke-dasharray="1 1"') if i*10.5+2.5<=HW else ''
    y0=BY+1.6; o+=rect(X(BX),Y(y0),100,1.6,'#2e7d32')+text(X(BX+50),Y(BY)+3.4,'board 100 mm, underside at 24 from the lower edge',2.5)
    for n,x in DEV.items(): o+=(rect(X(BX+x-7.85),Y(y0+24.6),15.7,20.5,'#444')+text(X(BX+x),Y(y0+28),n,2.6,w='bold')) if n[0]=='Q' else rect(X(BX+x-5),Y(y0+19.5),10,15.7,'#444')+text(X(BX+x),Y(y0+28),n,2.6,w='bold')
    o+=rect(X(BX+HEEL[0]),Y(y0+26),HEEL[1]-HEEL[0],5,'#cfe6f5','#2b7bb9',.3)
    o+=rect(X(BX+56-7),Y(y0+21.5),14,19.5,'none','#0a66b8',.5,'stroke-dasharray="1.5 .8"')
    o+=rect(X(BX+5),Y(y0+26),90,20,'#cdd3d8','#333',.4,'fill-opacity=".72"')+text(X(BX+8),Y(y0+11.5),'',2)
    for g in GX[1:3]: o+=f'<circle cx="{X(g)}" cy="{Y(y0+SCREW)}" r="1.7" fill="#fff" stroke="#000" stroke-width=".4"/>'+text(X(g),Y(y0+SCREW)+5.2,'M3',2.2)
    for g in(GX[0],GX[3]):
        for y in(8,67): o+=f'<circle cx="{X(g)}" cy="{Y(y)}" r="1.7" fill="#fff" stroke="#000" stroke-width=".4"/>'
    for i,g in enumerate(GX): o+=line(X(g),Y(0),X(g),Y(-6),'#777',.15)
    o+=dim(X(0),Y(-6),X(GX[0]),Y(-6),'6.5')+dim(X(GX[0]),Y(-6),X(GX[1]),Y(-6),'42')+dim(X(GX[1]),Y(-6),X(GX[2]),Y(-6),'42')+dim(X(GX[2]),Y(-6),X(GX[3]),Y(-6),'42')
    o+=dim(X(0),Y(75)-3,X(HW),Y(75)-3,'about 148.5 (300 mm heatsink cut in half between two fins)')
    o+=dim(X(HW)+5,Y(0),X(HW)+5,Y(8),'8')+dim(X(HW)+5,Y(8),X(HW)+5,Y(67),'59')+dim(X(HW)+11,Y(0),X(HW)+11,Y(y0+SCREW),f'{y0+SCREW:.1f}')+dim(X(HW)+17,Y(0),X(HW)+17,Y(75),'75')
    for r in((X(HW),Y(8)),(X(HW),Y(67))): o+=line(X(GX[3])+2,r[1],r[0]+6,r[1],'#777',.12)
    o+=line(X(GX[2])+2,Y(y0+SCREW),X(HW)+12,Y(y0+SCREW),'#777',.12)
    return o
def endview():
    o=''; ox,oy=235,122; Y=lambda y:oy-y; Z=lambda z:ox+z
    o+=text(ox+70,16,'End view of one row (scale 1:1)',4,w='bold')
    o+=rect(Z(-8),Y(82),2,94,'#888')+rect(Z(-6),Y(80),1,90,'#cfe6f5','#2b7bb9',.2)+text(Z(-9.5),Y(38),'steel mounting plate',2.4,rot=-90)
    o+=rect(Z(0),Y(75),44,75,'#fbe3e0','#b03024',.3)+rect(Z(44),Y(75),5,75,'#f6c9c4','#b03024',.4)+text(Z(20),Y(36),'fins',2.8)+text(Z(20),Y(32),'(air goes up)',2.4)+arrow(Z(10),Y(18),Z(10),Y(30))
    for y in(8,67): o+=rect(Z(-6),Y(y+2.75),50,5.5,'#fff','#333',.3)+rect(Z(49),Y(y+2.7),2.2,5.4,'#fff','#333',.3)
    y0=BY+1.6; o+=rect(Z(49),Y(y0),100,1.6,'#2e7d32')+rect(Z(49),Y(y0+24.6),5,20.5,'#444')+line(Z(51.5),Y(y0+4),Z(51.5),Y(y0),'#777',.6)+rect(Z(54),Y(y0+26),6,20,'#cdd3d8','#333',.3)+rect(Z(49),Y(y0+26),5,5,'none','#2b7bb9',.4,'stroke-dasharray="1 .6"')
    o+=line(Z(38),Y(y0+SCREW),Z(63),Y(y0+SCREW),'#000',1.1)+rect(Z(41.5),Y(y0+16.2),2.4,5.5,'#777')+rect(Z(60),Y(y0+16.2),3,5.5,'#777')
    o+=rect(Z(62),Y(y0+19),26.5,11,'#d66','#333',.2)+rect(Z(73),Y(y0+25),27,12.5,'#58a','#333',.2,'fill-opacity=".6"')
    o+=arrow(Z(146),Y(y0+SCREW),Z(66),Y(y0+SCREW),'#0a66b8',.5)+text(Z(122),Y(y0+16),'long 2.5 mm hex key',2.4,c='#0a66b8')
    o+=rect(Z(140),Y(BY),15,2,'#cfe6f5','#2b7bb9',.3)+rect(Z(140),Y(BY),2,15,'#cfe6f5','#2b7bb9',.3)+text(Z(128),Y(BY-10),'15 x 15 plastic angle',2.4,'end')+text(Z(128),Y(BY-13.5),'under both boards, at H3 and H4',2.4,'end')+line(Z(129),Y(BY-10),Z(139),Y(BY-6),'#777',.15)
    for (a,b,t,c,d) in((57,70.5,'clamp bar: aluminium 20 x 6 x 90 mm',57,y0+25),(57,66,'heel: 5 x 5 x 46 mm plastic strip, between Q102 and Q202',51.5,y0+24),(57,75,'nylon M3 screw into a nylon spacer',51,67)): o+=text(Z(a+14),Y(b),t,2.4,'start')+line(Z(a+13),Y(b)-.8,Z(c),Y(d),'#777',.15)
    o+=dim(Z(-6),Y(-6),Z(0),Y(-6),'6')+dim(Z(0),Y(-6),Z(49),Y(-6),'49')+dim(Z(49),Y(-6),Z(149),Y(-6),'100')
    return o
N2=['Making and fitting one board module (make four)',
'1. Cut the 300 mm heatsink across its 75 mm width, midway between two fins, as near the middle as the fins allow. File the edge smooth. Air must run along the fins, bottom to top.',
'2. Measure the base thickness (assumed 5 mm). Mark the holes from the real fins: every hole must come out in the middle of a gap. Keep the 42 mm steps; slide the board to suit. Drill 3.4 mm and deburr.',
'3. Thin thermal paste under Q102, D2 and Q202. D6: a silicone or mica pad 1.5 mm larger all round (14 x 20 mm), no paste. D6 is the ELECTRODE: touching the heatsink shorts it to the bus.',
'4. Stick 0.5 mm silicone on the fronts of D2 and D6 (4.5 mm thick; Q102 and Q202 are 5 mm). Put the 5 x 5 x 46 mm heel strip between Q102 and Q202, then a full 0.5 mm silicone strip and the bar. Two M3 x 25 screws, 0.3 Nm. Live.',
'5. Before fitting power: meter from D6 tab to heatsink must read open (or a diode drop one way). Heatsink to steel plate and to its neighbours must read open.',
'6. Spacers: four nylon M3 hex, 50 mm in all (6 mm gap + 49 mm heatsink - base). Nylon screws on the heatsink side, steel at the plate. Put 1 mm plastic sheet on the plate behind all four halves.',
'7. NTC (main J903): on half 4, 15 mm from the centre of Q202, over an insulating pad rated 1000 V or more, held by a nylon screw. The heatsink is live and the NTC wires go to the logic.',
'8. SW3 (85 C) on half 4 as well: its contacts are insulated from its metal cap, but its mounting tab becomes live. SW4 (90 C) on heatsink C beside the 75 ohm resistor.',
'Heatsink C is not cut. It carries only parts with insulated bases (IGBT module, R1, 75 ohm), so bolt it down with metal spacers and earth it. Paste under all three.',
'IGBT module: measure yours (space allowed 110 x 64 mm). M5 screws tapped into the base if it is 5 mm or thicker, otherwise into 8 mm wide steel strips slid between the fins.']
s2=module()+endview()+''.join(text(12,146+i*11.3,'',1) for i in range(0))
y=147
for i,t in enumerate(N2):
    s2+=text(12,y,t,3.6 if i==0 else 3.05,'start','bold' if i==0 else 'normal'); y+=7 if i==0 else 6.1
s2+=text(12,y+4,'Predicted temperatures (calculated, about +/-30%, not measured). Limits: Pico stops at 64 C, main board trips at 70 C, thermostat 85 C.',3.2,'start','bold'); y+=10
T=[('','Room','NTC reads','Q2 chip','IGBT row'),('8 x 5 A at 40% on, normal gap','25 C','46 C','58 C','44 C'),('same','35 C','56 C','68 C','54 C'),('8 x 5 A at 40% on, dirty gap that never clears','25 C','65 C: stops','89 C','49 C'),('Both fans stopped, normal gap','25 C','over 50 C and climbing: stops','over 62 C','')]
for i,r in enumerate(T):
    for x,t in zip((12,120,150,195,230),r): s2+=text(x,y+i*5.2,t,2.9,'start','bold' if i==0 else 'normal')
open('case_layout.html','w',encoding='utf8').write('<!doctype html><meta charset="utf-8"><title>EDM supply case layout Rev B</title><style>@page{size:420mm 297mm;margin:0}body{margin:0}svg{display:block;page-break-after:always}svg:last-child{page-break-after:auto}</style>'+sheet(s1,'Sheet 1: where everything goes')+sheet(s2,'Sheet 2: channel board modules'))
print('written: case_layout.html, case_drill_plate.csv')
