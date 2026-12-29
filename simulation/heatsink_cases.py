# Heat, airflow and temperatures for the three heatsink rows (section 33). Plain Python: python heatsink_cases.py
# Rows in the air tunnel, coolest air first: A = boards 1 and 2, B = boards 3 and 4, C = IGBT module, R1, 75 ohm ignition resistor.
# Each row is one Altronics H0545 (300 x 75 x 49 mm, fins across the 75 mm). A and B are cut in half, one half per board.
import math
# --- heatsink, from the catalogue drawing. BASE is NOT on the drawing: assumed
W,L,H,PITCH,FIN,BASE,K=.300,.075,.049,.0105,.0025,.005,150.
RHO,CP,NU,KA,PR=1.13,1007.,1.68e-5,.027,.71
GAP=PITCH-FIN; NG=int(W/PITCH); FH=H-BASE; AFLOW=NG*GAP*FH; DH=2*GAP*FH/(GAP+FH)
# --- fans: Arctic P12 Max data sheet, 137.69 m3/h free air, 4.35 mmH2O. Straight line between them (real curves sag in the middle)
QMAX,PMAX=137.69/3600,4.35*9.81
def drop(v,rows=3):                      # pressure drop of the tunnel in Pa at speed v between the fins
    re=max(v*DH/NU,1); f=max(16/re,.079*re**-.25)
    row=4*f*L/DH+.45+.6                  # friction + entry + exit of each row
    a=AFLOW/(6*math.pi*.025**2)          # outlet: six 50 mm holes in the top wall, with mesh
    inlet=1.5*(AFLOW/(2*.0095))**2       # dust filters and finger guards on two 120 mm fans (assumed loss)
    return .5*RHO*v*v*(rows*row+1.0+2.0*a*a+inlet)
def speed(fans=2,eff=.7):                # eff: allowance for the sagging fan curve and the bent inlet
    lo,hi=0,20
    for _ in range(60):
        v=(lo+hi)/2; q=v*AFLOW/fans
        if eff*PMAX*(1-q/QMAX)>drop(v): lo=v
        else: hi=v
    return lo
def rsink(v):                            # one full row, forced air: flat-plate heat transfer over a 75 mm fin, with fin efficiency
    h=.664*(v*L/NU)**.5*PR**(1/3)*KA/L; m=math.sqrt(2*h/(K*FIN)); eta=math.tanh(m*FH)/(m*FH)
    return 1/(h*(2*NG*FH*L*eta+NG*GAP*L))
def spread(r1=.0085,r2=.040): return math.log(r2/r1)/(2*math.pi*K*BASE)       # from under one device out to the average of the base
# --- heat
VSUP=36.0
def heat(ch,amps,duty,vgap,fp=20e3):
    iav=ch*amps*duty; ipk=ch*amps
    vigbt=.9+.012*iav; bus=VSUP-.1*iav-vigbt                        # boards store charge, so the IGBT and R1 carry near-steady current
    vd2=.75 if amps*2>5 else .65
    vq=max(bus-vd2-.1*amps-vgap,.5*amps)                           # what is left over is across Q2
    q=vq*amps*duty; d2=vd2*2*amps*duty; rs=.1*amps*amps*duty        # per Q2, per D2 (two channels), per sense resistor
    r75=min(.38e-3*fp,28)
    return dict(iav=iav,q=q,d2=d2,rs=rs,board=2*q+d2,igbt=vigbt*iav+3,r1=.1*iav*iav*1.1,r75=r75,vq=vq)
CASES=[('8 x 5 A, 40% on, normal gap 25 V',8,5,.40,25),('6 x 5 A, 50% on, normal gap 25 V',6,5,.50,25),('8 x 5 A, 40% on, dirty gap 18 V all the time',8,5,.40,18),
       ('8 x 5 A, 40% on, gap SHORTED all the time',8,5,.40,0)]
RJC,RCS,RPAD=.45,.24,.9                  # Q2 = IRFP460 in TO-247 (IXTH30N25L2 is lower: .35 junction to case)
def temps(c,amb,v,rs=None):
    h=heat(*c[1:]); boards=c[1]/2; r=rs or rsink(v); mc=RHO*CP*v*AFLOW if v else 1e9
    nA=min(boards,2); nB=boards-nA; out={}; t=amb
    for n,row in ((nA,'A'),(nB,'B')):
        p=n*h['board']; half=h['board']*r*2 if n else 0      # one board heats one half of a row
        out[row]=t+half+p/mc/2; t+=p/mc
    pc=h['igbt']+h['r1']+h['r75']; out['C']=t+pc*r+pc/mc/2; t+=pc/mc
    hot=max(out['A'],out['B']); out['case Q2']=hot+h['q']*spread(); out['Tj']=out['case Q2']+h['q']*(RJC+RCS); out['air out']=t
    out['ntc']=hot+.5*h['q']*spread(); return h,out
if __name__=='__main__':
    v=speed(); print(f'Tunnel: {v:.1f} m/s between the fins, {v*AFLOW*3600:.0f} m3/h, {drop(v):.0f} Pa. One row: {rsink(v):.2f} C/W forced (catalogue: 0.37 C/W without a fan)')
    v1=speed(1); print(f'One fan stopped (its opening blocked): {v1:.1f} m/s, {rsink(v1):.2f} C/W.  Spreading under one Q2: {spread():.2f} C/W')
    print(f'{"case":46s} room | per Q2  boards  IGBT   R1  75R W | row A  row B  row C  NTC spot  Q2 tab  Q2 chip  air out C')
    for c in CASES:
        for amb in (25,35):
            h,o=temps(c,amb,v); print(f'{c[0]:46s} {amb:3d}  | {h["q"]:5.1f} {h["board"]*c[1]/2:7.0f} {h["igbt"]:6.0f} {h["r1"]:4.0f} {h["r75"]:4.0f}   | '+'  '.join(f'{o[k]:5.0f}' for k in('A','B','C','ntc','case Q2','Tj','air out')))
    print('Model 30% worse than calculated (heatsink base, dust, wrong assumptions):')
    for c in CASES[:3]:
        for amb in (25,35): h,o=temps(c,amb,v,1.3*rsink(v)); print(f'  {c[0]:46s} {amb}: NTC spot {o["ntc"]:.0f}, Q2 chip {o["Tj"]:.0f}, row C {o["C"]:.0f}')
    print('Both fans stopped, still air inside (0.37 C/W, no allowance for the closed case):'); h,o=temps(CASES[0],25,0,.37); print(f'  NTC spot {o["ntc"]:.0f}, Q2 chip {o["Tj"]:.0f}')
    # rest of the box: third fan
    h=heat(*CASES[0][1:]); ps=VSUP*h['iav']*(1/.89-1)+3*4+6+8*h['rs']+8; q3=.55*QMAX; print(f'Rest of the box: about {ps:.0f} W, third fan at {q3*3600:.0f} m3/h: air rises {ps/(RHO*CP*q3):.0f} C')
    print(f'Total heat into the room: {h["board"]*4+h["igbt"]+h["r1"]+h["r75"]+ps:.0f} W')
