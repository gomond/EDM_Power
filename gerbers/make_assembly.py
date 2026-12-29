# JLCPCB assembly files for all four boards: small surface-mount parts only. Reads the boards, never changes them. Run from the EDM_Power folder:
#   "/c/Program Files/KiCad/10.0/bin/python.exe" gerbers/make_assembly.py          then look at gerbers/assembly/*_pin1_check.png
import pcbnew,csv,re,os,subprocess,tempfile
# output name: board file, small parts expected, parts deliberately left out
BOARDS={'addon_2ch':('addon_2ch/addon_2ch.kicad_pcb',69,{}),
 'main':('EDM_Power.kicad_pcb',77,{'R909':'only 2 in stock at JLCPCB on 2026-12-29'}),
 'ignition':('ignition/ignition.kicad_pcb',29,{}),'control':('control/control.kicad_pcb',52,{})}
# size on the board: value: (stock number, maker's part). Checked at LCSC/JLCPCB on 2026-12-29
PART={
'R_0805':{'4R7':('C17675','0805W8F470KT5E'),'10R':('C17415','0805W8F100JT5E'),'22R':('C17561','0805W8F220JT5E'),'47R':('C17714','0805W8F470JT5E'),'300R':('C17617','0805W8F3000T5E'),
 '330R':('C17630','0805W8F3300T5E'),'1k':('C17513','0805W8F1001T5E'),'1k2':('C17379','0805W8F1201T5E'),'2k':('C17604','0805W8F2001T5E'),'2k2':('C17520','0805W8F2201T5E'),
 '4k3':('C17667','0805W8F4301T5E'),'4k7':('C17673','0805W8F4701T5E'),'6k8':('C17772','0805W8F6801T5E'),'7k15':('C17806','0805W8F7151T5E'),'7k87':('C17810','0805W8F7871T5E'),
 '10k':('C17414','0805W8F1002T5E'),'10k7':('C273918','RC0805FR-0710K7L'),'12k':('C17444','0805W8F1202T5E'),'40k2':('C17678','0805W8F4022T5E'),'47k':('C17713','0805W8F4702T5E'),
 '56k':('C17756','0805W8F5602T5E'),'100k':('C149504','0805W8F1003T5E'),'150k':('C17470','0805W8F1503T5E')},
'R_1206':{'1k':('C4410','1206W4F1001T5E'),'2k7':('C17950','1206W4F2701T5E'),'49k9':('C18017','1206W4F4992T5E'),'390k 200V':('C17933','1206W4F3903T5E')},
'R_Array_Convex_4x0603':{'4x100R':('C25506','4D03WGJ0101T5E'),'4x100k':('C1996','4D03WGJ0104T5E')},
'C_0805':{'10pF':('C107107','CC0805JRNPO9BN100'),'100pF':('C62768','CC0805JRNPO9BN101'),'470pF':('C62771','CC0805JRNPO9BN471'),'4.7nF':('C1744','0805B472K500NT'),
 '10nF':('C83170','CC0805KRX7R9BB103'),'100nF':('C49678','CC0805KRX7R9BB104'),'1uF':('C28323','CL21B105KBFNNNE')},
'C_1206':{'1uF':('C107185','CC1206KKX7R9BB105'),'4.7uF':('C363926','C3216X7R1E475KT000N'),'10uF':('C14860','CL31B106KAHNNNE')},
'D_SOD-123':{'9.1V':('C19077407','BZT52C9V1'),'15V':('C19077412','BZT52C15'),'18V':('C43490','BZT52C18'),'1N4148':('C81598','1N4148W'),'1N4148W':('C81598','1N4148W')},
'D_SMA':{'SS14':('C2480','SS14')},'D_SMB':{'SMBJ15A':('C188412','SMBJ15A')},
'SOT-23':{'MMBT3904':('C20526','MMBT3904'),'BAT54C':('C2135','BAT54C'),'BAT54S':('C83935','BAT54S'),'MCP130T-300':('C410526','MCP130T-300I/TT')},
'SOT-23-5':{'74LVC1G32':('C10096','SN74LVC1G32DBVR'),'TLV7031':('C2869832','TLV7031DBVR'),'TLV3201':('C105188','TLV3201AIDBVR')},
'SOT-23-6':{'TS5A3159':('C92485','TS5A3159DBVR')},'SOT-89':{'L78L05':('C42738','L78L05ABUTR')},'SOT-223':{'TLV1117LV33':('C15578','TLV1117LV33DCYR')},
'VSSOP-8':{'TMUX6219':('C2876423','TMUX6219DGKR')},
'SOIC-8':{'OPA197':('C79274','OPA197IDR'),'LM393':('C7955','LM393DR2G'),'INA240A1':('C2060769','INA240A1DR')},
'SOIC-14':{'74HC00':('C10090','SN74HC00DR'),'74HC32':('C6838','SN74HC32DR'),'74HC132':('C350560','SN74HC132DR'),'LM339':('C63821','LM339DR2G')},
'SOIC-16':{'74HC165':('C61060','SN74HC165DR')},'SOIC-16W':{'ISO6741':('C5216432','ISO6741DWR'),'ISO6742F':('C5216408','ISO6742FDWR')},'SOIC-20W':{'74AHC541':('C913849','SN74AHC541DWR')}}
# JLCPCB draws some packages turned from KiCad's. Degrees to add, from the table in the export tool JLCPCB recommends (bennymeg/JLC-Plugin-for-KiCad), except SOT-89: that table's 180 was wrong for C42738 in JLCPCB's preview on 2026-12-29. CHECK in the maker's preview
TURN=[('SOT-23',180),('SOT-89',0),('SOT-223',180),('SOIC-',270),('VSSOP-8',270),('R_Array_Convex',90),('D_',0),('R_',0),('C_',0)]
# never yet seen in JLCPCB's preview: orange in the picture (SOIC-14, 16 and 20 are the same family as SOIC-8 and 16W, which were right)
UNSEEN=('SOT-223','D_SMA','D_SMB','R_Array_Convex_4x0603')
# JLCPCB's SOT-89 has its centre 0.64 mm nearer the legs than KiCad's (measured in its preview on 2026-12-29). mm to move, right and up, for a part at 0 degrees
SHIFT={'SOT-89':(-0.64,0)}
mm=pcbnew.ToMM; key=lambda r:(re.match(r'\D+',r)[0],int(re.search(r'\d+',r)[0]))
def package(fp):
    hit=[s for s in PART if re.match(re.escape(s)+r'(?=$|_|-3)',fp)]; assert len(hit)==1,(fp,hit); return hit[0]
def make(name,BOARD,EXPECT,skip):
    OUT='gerbers/assembly/'+name+'_'; b=pcbnew.LoadBoard(BOARD); rows=[]; left=[]; pin1=[]
    for f in b.GetFootprints():
        r=f.GetReference(); fp=f.GetFPID().GetUniStringLibItemName()
        if r[0]=='H': continue
        if r in skip or any(p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH for p in f.Pads()): left.append(r); continue
        assert not f.IsFlipped() and not f.IsDNP(),r
        size=package(fp); c,mpn=PART[size][f.GetValue()]; o=f.GetOrientationDegrees()
        t=next(t for s,t in TURN if fp.startswith(s)); p=f.GetPosition(); dx,dy=SHIFT.get(size,(0,0)); assert not (dx or dy) or o==0,r
        rows.append(dict(r=r,v=f.GetValue(),c=c,mpn=mpn,size=re.sub(r'^(R_Array_Convex_|[RCD]_)|W$','',size),x=mm(p.x)+dx,y=-mm(p.y)+dy,rot=round((o+t)%360,2)))
        if r[0] in 'UQD' or size in UNSEEN: q=next(p for p in f.Pads() if p.GetNumber()=='1').GetPosition(); pin1.append((r,mm(q.x),mm(q.y),size in UNSEEN))
    rows.sort(key=lambda q:key(q['r'])); left.sort(key=key)
    assert len(rows)==EXPECT and len({q['r'] for q in rows})==EXPECT,(name,len(rows)); assert set(skip)<=set(left)
    G={}
    for q in rows: G.setdefault(q['c'],[]).append(q)
    with open(OUT+'BOM_jlcpcb.csv','w',newline='') as h:
        w=csv.writer(h); w.writerow(['Comment','Designator','Footprint','JLCPCB Part #','Manufacturer Part','Quantity'])
        for c,g in G.items(): w.writerow([g[0]['v'],','.join(q['r'] for q in g),g[0]['size'],c,g[0]['mpn'],len(g)])
    with open(OUT+'CPL_jlcpcb.csv','w',newline='') as h:
        w=csv.writer(h); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
        for q in rows: w.writerow([q['r'],'%.4fmm'%q['x'],'%.4fmm'%q['y'],'Top','%g'%q['rot']])
    # pin 1 picture. All four boards have their top left corner at 0,0
    K="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"; T=tempfile.mkdtemp().replace('\\','/')
    subprocess.run([K,'pcb','export','svg','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','--black-and-white','-l','F.Mask,F.Silkscreen,Edge.Cuts','-o',T+'/b.svg',BOARD],check=True,capture_output=True)
    bb=b.GetBoardEdgesBoundingBox(); w_mm,h_mm=round(mm(bb.GetWidth())),round(mm(bb.GetHeight())); assert abs(mm(bb.GetX()))<.1 and abs(mm(bb.GetY()))<.1
    k=18; W,H=w_mm*k,h_mm*k
    d=''.join(f'<circle cx="{x*k:.1f}" cy="{y*k:.1f}" r="9" fill="{"#ff9000" if u else "#ff1020"}" stroke="#fff" stroke-width="2"/>' for _,x,y,u in pin1)
    open(T+'/b.html','w').write(f'<body style="margin:0;background:#fff"><div style="position:relative;width:{W}px;height:{H}px"><img src="b.svg" style="width:{W}px;opacity:.5"><svg style="position:absolute;left:0;top:0" width="{W}" height="{H}">{d}</svg></div>')
    png=os.path.abspath(OUT+'pin1_check.png')
    if os.path.exists(png): os.remove(png)
    subprocess.run(["C:/Program Files/Google/Chrome/Application/chrome.exe",'--headless','--disable-gpu','--allow-file-access-from-files','--user-data-dir='+T+'/c','--hide-scrollbars',f'--window-size={W},{H}','--screenshot='+png,'file:///'+T+'/b.html'],capture_output=True,timeout=60)
    assert os.path.exists(png),'no picture'
    e=min((min(q['x'],w_mm-q['x'],-q['y'],h_mm+q['y']),q['r']) for q in rows)
    print(f'{name}: {len(rows)} parts, {len(G)} kinds, {len(pin1)} dots ({sum(u for *_,u in pin1)} orange). Nearest to an edge: {e[1]}, {e[0]:.1f} mm. Left for hand soldering ({len(left)}):',' '.join(left))
if __name__=='__main__':
    for n,a in BOARDS.items(): make(n,*a)
