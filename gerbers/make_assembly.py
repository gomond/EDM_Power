# JLCPCB assembly files for the add-on board: small surface-mount parts only. Reads the board, never changes it. Run from the EDM_Power folder:
#   "/c/Program Files/KiCad/10.0/bin/python.exe" gerbers/make_assembly.py          then look at gerbers/assembly/addon_2ch_pin1_check.png
import pcbnew,csv,re,os,subprocess,sys,tempfile
BOARD='addon_2ch/addon_2ch.kicad_pcb'; OUT='gerbers/assembly/addon_2ch_'; EXPECT=69
# (value, footprint start): stock number, maker's part, size. Checked at LCSC/JLCPCB on 2026-12-29
PART={'100nF':('C49678','CC0805KRX7R9BB104','0805'),'1uF':('C28323','CL21B105KBFNNNE','0805'),'10uF':('C14860','CL31B106KAHNNNE','1206'),
 '4R7':('C17675','0805W8F470KT5E','0805'),'10R':('C17415','0805W8F100JT5E','0805'),'47R':('C17714','0805W8F470JT5E','0805'),'300R':('C17617','0805W8F3000T5E','0805'),'1k':('C17513','0805W8F1001T5E','0805'),
 '1k2':('C17379','0805W8F1201T5E','0805'),'2k':('C17604','0805W8F2001T5E','0805'),'10k':('C17414','0805W8F1002T5E','0805'),'100k':('C149504','0805W8F1003T5E','0805'),'150k':('C17470','0805W8F1503T5E','0805'),
 '9.1V':('C19077407','BZT52C9V1','SOD-123'),'15V':('C19077412','BZT52C15','SOD-123'),'MMBT3904':('C20526','MMBT3904','SOT-23'),'TS5A3159':('C92485','TS5A3159DBVR','SOT-23-6'),
 'TMUX6219':('C2876423','TMUX6219DGKR','VSSOP-8'),'74LVC1G32':('C10096','SN74LVC1G32DBVR','SOT-23-5'),'OPA197':('C79274','OPA197IDR','SOIC-8'),'ISO6741':('C5216432','ISO6741DWR','SOIC-16'),
 'TLV7031':('C2869832','TLV7031DBVR','SOT-23-5'),'L78L05':('C42738','L78L05ABUTR','SOT-89')}
# JLCPCB draws some packages turned from KiCad's. Degrees to add, from the table in the export tool JLCPCB recommends (bennymeg/JLC-Plugin-for-KiCad), except SOT-89: that table's 180 was wrong for C42738 in JLCPCB's preview on 2026-12-29. CHECK in the maker's preview
TURN=[('SOT-23',180),('SOT-89',0),('SOIC-',270),('VSSOP-8_3x3',270),('D_SOD-123',0),('R_0805',0),('C_0805',0),('C_1206',0)]
# JLCPCB's SOT-89 has its centre 0.64 mm nearer the legs than KiCad's (measured in its preview on 2026-12-29). mm to move, right and up, for a part at 0 degrees
SHIFT={'SOT-89':(-0.64,0)}
b=pcbnew.LoadBoard(BOARD); mm=pcbnew.ToMM; rows=[]; left=[]; pin1=[]
for f in b.GetFootprints():
    r=f.GetReference(); fp=f.GetFPID().GetUniStringLibItemName()
    if r[0]=='H': continue
    if any(p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH for p in f.Pads()): left.append(r); continue
    assert not f.IsFlipped() and not f.IsDNP(),r
    c,mpn,size=PART[f.GetValue()]; assert size.replace('SOD-123','D_SOD-123') in fp,(r,fp,size)
    t=next(t for s,t in TURN if fp.startswith(s)); p=f.GetPosition(); dx,dy=SHIFT.get(size,(0,0)); assert not (dx or dy) or f.GetOrientationDegrees()==0,r
    rows.append(dict(r=r,v=f.GetValue(),c=c,mpn=mpn,size=size,x=mm(p.x)+dx,y=-mm(p.y)+dy,rot=round((f.GetOrientationDegrees()+t)%360,2),k=f.GetOrientationDegrees(),t=t))
    if r[0] in 'UQD': q=next(p for p in f.Pads() if p.GetNumber()=='1').GetPosition(); pin1.append((r,mm(q.x),mm(q.y)))
key=lambda r:(re.match(r'\D+',r)[0],int(re.search(r'\d+',r)[0])); rows.sort(key=lambda q:key(q['r'])); left.sort(key=key)
assert len(rows)==EXPECT and len({q['r'] for q in rows})==EXPECT
G={}
for q in rows: G.setdefault(q['c'],[]).append(q)
with open(OUT+'BOM_jlcpcb.csv','w',newline='') as h:
    w=csv.writer(h); w.writerow(['Comment','Designator','Footprint','JLCPCB Part #','Manufacturer Part','Quantity'])
    for c,g in G.items(): w.writerow([g[0]['v'],','.join(q['r'] for q in g),g[0]['size'],c,g[0]['mpn'],len(g)])
with open(OUT+'CPL_jlcpcb.csv','w',newline='') as h:
    w=csv.writer(h); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for q in rows: w.writerow([q['r'],'%.4fmm'%q['x'],'%.4fmm'%q['y'],'Top','%g'%q['rot']])
# pin 1 picture
K="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; T=tempfile.mkdtemp().replace('\\','/')
subprocess.run([K,'pcb','export','svg','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','--black-and-white','-l','F.Mask,F.Silkscreen,Edge.Cuts','-o',T+'/b.svg',BOARD],check=True,capture_output=True)
bb=b.GetBoardEdgesBoundingBox(); W=1800; k=W/100
d=''.join(f'<circle cx="{x*k:.1f}" cy="{y*k:.1f}" r="9" fill="#ff1020" stroke="#fff" stroke-width="2"/>' for _,x,y in pin1)
open(T+'/b.html','w').write(f'<body style="margin:0;background:#fff"><div style="position:relative;width:{W}px;height:{W}px"><img src="b.svg" style="width:{W}px;opacity:.5"><svg style="position:absolute;left:0;top:0" width="{W}" height="{W}">{d}</svg></div>')
subprocess.run(["C:/Program Files/Google/Chrome/Application/chrome.exe",'--headless','--disable-gpu','--allow-file-access-from-files','--user-data-dir='+T+'/c','--hide-scrollbars',f'--window-size={W},{W}','--screenshot='+os.path.abspath(OUT+'pin1_check.png'),'file:///'+T+'/b.html'],capture_output=True,timeout=60)
e=min(min(q['x'],100-q['x'],-q['y'],100+q['y']) for q in rows)
print(f'{len(rows)} parts, {len(G)} kinds, {len(pin1)} with a pin 1. Nearest to an edge: {e:.1f} mm. Left for hand soldering ({len(left)}):',' '.join(left))
