# Redraws every Gerber with its own small reader and compares it with KiCad's picture of the same board layer, and compares every hole.
# Run with KiCad's Python:  python check_gerbers.py <board.kicad_pcb> <gerber folder> <folder of KiCad layer PNGs, 20 px/mm>
import sys,os,re,math,glob,collections
import pcbnew
from PIL import Image,ImageDraw,ImageFilter,ImageChops
S=20
def rot(x,y,a): a=math.radians(a); return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
class G:
    def __init__(s,path,w,h):
        s.im=Image.new('L',(round(w*S),round(h*S)),0); s.d=ImageDraw.Draw(s.im); s.ap={}; s.mac={}; s.pol=255; s.objs=0; s.un=set(); s.pads=set()
        t=open(path,encoding='utf8').read(); x=y=0.; cur=None; mode=1; reg=None; pts=[]; att=None; quad=0
        for m in re.finditer(r'%(.*?)%|([^*%]+)\*',t,re.S):
            if m[1] is not None:
                b=m[1].replace('\n','').rstrip('*'); 
                if b.startswith('FS'): s.div=10**int(re.search(r'X\d(\d)',b)[1])
                elif b.startswith('MO'): assert b=='MOMM',b
                elif b.startswith('AM'): n,*p=b[2:].split('*'); s.mac[n]=p
                elif b.startswith('ADD'): q=re.match(r'ADD(\d+)([^,]+),?(.*)',b); s.ap[int(q[1])]=(q[2],[float(v) for v in q[3].split('X')] if q[3] else [])
                elif b.startswith('LP'): s.pol=255 if b[2]=='D' else 0
                elif b.startswith('TO.P,'): att=tuple(b[5:].split(',')[:2])
                elif b.startswith('TD'): att=None
                elif b[:2] in('TF','TA','TO'): pass
                else: s.un.add(b[:6])
                continue
            c=m[2].strip()
            if c.startswith('G04') or c in('M02','G75','G90','G71'): continue
            q=re.match(r'G0?([123])(?=[XYIJD]|$)',c)
            if q: mode=int(q[1]); c=c[q.end():]
            if not c: continue
            if c=='G36': reg=[]; pts=[]; continue
            if c=='G37':
                if len(pts)>2: reg.append(pts)
                for p in reg: s.d.polygon([s.px(*u) for u in p],fill=s.pol)
                s.objs+=1; reg=None; continue
            q=re.fullmatch(r'D(\d+)',c)
            if q and int(q[1])>=10: cur=int(q[1]); continue
            q=re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])',c)
            if not q: s.un.add(c[:12]); continue
            nx=int(q[1])/s.div if q[1] else x; ny=int(q[2])/s.div if q[2] else y; op=int(q[5])
            if op==1:
                path_=[(nx,ny)] if mode==1 else s.arc(x,y,nx,ny,int(q[3] or 0)/s.div,int(q[4] or 0)/s.div,mode)
                if reg is None: s.stroke([(x,y)]+path_,cur); s.objs+=1
                else: pts+=path_
            elif op==2:
                if reg is not None:
                    if len(pts)>2: reg.append(pts)
                    pts=[(nx,ny)]
            else: s.flash(nx,ny,cur); s.objs+=1; att and s.pads.add((*att,round(nx,2),round(-ny,2)))
            x,y=nx,ny
    def px(s,x,y): return x*S-.5,-y*S-.5
    def arc(s,x,y,nx,ny,i,j,mode):
        cx,cy=x+i,y+j; r=math.hypot(i,j); a=math.atan2(y-cy,x-cx); b=math.atan2(ny-cy,nx-cx)
        if mode==3 and b<=a+1e-9: b+=2*math.pi
        if mode==2 and b>=a-1e-9: b-=2*math.pi
        n=max(8,int(abs(b-a)*r*8)); return [(cx+r*math.cos(a+(b-a)*k/n),cy+r*math.sin(a+(b-a)*k/n)) for k in range(1,n+1)]
    def disc(s,x,y,r): X,Y=s.px(x,y); s.d.ellipse([X-r*S,Y-r*S,X+r*S,Y+r*S],fill=s.pol)
    def poly(s,p): s.d.polygon([s.px(*u) for u in p],fill=s.pol)
    def seg(s,x,y,u,v,w):
        L=math.hypot(u-x,v-y)
        if L: a,b=-(v-y)/L*w/2,(u-x)/L*w/2; s.poly([(x+a,y+b),(u+a,v+b),(u-a,v-b),(x-a,y-b)])
    def stroke(s,p,cur):
        k,a=s.ap[cur]; assert k=='C',k
        for (x,y),(u,v) in zip(p,p[1:]): s.seg(x,y,u,v,a[0]); s.disc(x,y,a[0]/2); s.disc(u,v,a[0]/2)
    def flash(s,x,y,cur):
        k,a=s.ap[cur]
        if k=='C': s.disc(x,y,a[0]/2)
        elif k=='R': w,h=a[0]/2,a[1]/2; s.poly([(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)])
        elif k=='O':
            w,h=a[:2]; r=min(w,h)/2; u,v=(w/2-r,0) if w>h else (0,h/2-r); s.seg(x-u,y-v,x+u,y+v,2*r); s.disc(x-u,y-v,r); s.disc(x+u,y+v,r)
        else:
            f=lambda e:eval(re.sub(r'\$(\d+)',lambda m:f'a[{int(m[1])-1}]',e.replace('x','*').replace('X','*')),{'a':a})
            for p in s.mac[k]:
                if p.startswith('0 '): continue
                v=[f(e) for e in p.split(',')]; assert v[1]==1,p
                if v[0]==4: n=int(v[2]); s.poly([(lambda q:(x+q[0],y+q[1]))(rot(v[3+2*i],v[4+2*i],v[-1])) for i in range(n+1)])
                elif v[0]==1: q=rot(v[3],v[4],v[5] if len(v)>5 else 0); s.disc(x+q[0],y+q[1],v[2]/2)
                elif v[0]==20: A=rot(v[3],v[4],v[7]); B=rot(v[5],v[6],v[7]); s.seg(x+A[0],y+A[1],x+B[0],y+B[1],v[2])
                elif v[0]==21: s.poly([(lambda q:(x+q[0],y+q[1]))(rot(v[4]+i*v[2]/2,v[5]+j*v[3]/2,v[6])) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))])
                else: s.un.add('macro '+p[:20])
def drill(p):
    t=open(p).read(); assert 'METRIC' in t; T={k:float(v) for k,v in re.findall(r'^T(\d+)C([\d.]+)',t,re.M)}; o=collections.Counter(); c=None; body=t[t.index('\n%'):]
    for l in body.splitlines():
        if re.fullmatch(r'T\d+',l): c=l[1:]
        m=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',l)
        if m: o[(round(float(m[1]),2),round(-float(m[2]),2),round(T[c],2))]+=1
        elif 'G85' in l or l.startswith('G00'): raise SystemExit('slot not handled')
    return o
if __name__=='__main__':
    f,gd,ref=sys.argv[1:4]; b=pcbnew.LoadBoard(f); mm=pcbnew.ToMM; bb=b.GetBoardEdgesBoundingBox(); w,h=round(mm(bb.GetWidth()),0),round(mm(bb.GetHeight()),0); bad=0; n=os.path.basename(f)[:-10]
    EXT=dict(F_Cu='gtl',B_Cu='gbl',F_Mask='gts',B_Mask='gbs',F_Silkscreen='gto',B_Silkscreen='gbo',F_Paste='gtp',Edge_Cuts='gm1')
    for L,e in EXT.items():
        g=G(f'{gd}/{n}-{L}.{e}',w,h); r=Image.open(f'{ref}/{n}-{L}.png').convert('L').point(lambda v:255 if v<128 else 0)
        g.im.save(f'{ref}/{n}-{L}-gerber.png'); r=r.crop((0,0)+g.im.size)
        if 'Silk' in L: mk=Image.open(f'{ref}/{n}-{L[0]}_Mask.png').convert('L').point(lambda v:0 if v<128 else 255).crop((0,0)+g.im.size).filter(ImageFilter.MinFilter(3)); r=ImageChops.multiply(r,mk); g.im=ImageChops.multiply(g.im,mk)   # ink is cut away over bare pads on purpose
        er=lambda i,k:i.filter(ImageFilter.MinFilter(k)); A=ImageChops.subtract(er(g.im,3),r.filter(ImageFilter.MaxFilter(3))); B=ImageChops.subtract(er(r,3),g.im.filter(ImageFilter.MaxFilter(3)))
        cnt=lambda i:sum(i.histogram()[128:]); ok=not cnt(A) and not cnt(B) and not g.un; bad+=not ok
        print(('ok   ' if ok else 'FAIL '),n,L,f'{g.objs} objects, {100*cnt(g.im)/(g.im.size[0]*g.im.size[1]):.1f}% covered, extra {cnt(A)} px {A.getbbox()}, missing {cnt(B)} px {B.getbbox()}',g.un or '')
        if L in('F_Cu','B_Cu'):
            lay=pcbnew.F_Cu if L=='F_Cu' else pcbnew.B_Cu; want={(x.GetReference(),p.GetNumber(),round(mm(p.GetPosition().x),2),round(mm(p.GetPosition().y),2)) for x in b.GetFootprints() for p in x.Pads() if p.IsOnLayer(lay) and p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH and p.GetNumber()}
            miss=[q for q in want if not any(q[:2]==z[:2] and abs(q[2]-z[2])<.02 and abs(q[3]-z[3])<.02 for z in g.pads)]; print(('FAIL ' if miss else 'ok   '),n,L,f'{len(want)} pads, missing {miss[:4]}'); bad+=bool(miss)
    want={True:collections.Counter(),False:collections.Counter()}
    for x in b.GetFootprints():
        for p in x.Pads():
            s=p.GetDrillSize()
            if s.x: want[p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH][(round(mm(p.GetPosition().x),2),round(mm(p.GetPosition().y),2),round(mm(s.x),2))]+=1
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_VIA_T: want[True][(round(mm(t.GetPosition().x),2),round(mm(t.GetPosition().y),2),round(mm(t.GetDrillValue()),2))]+=1
    for k,nm in((True,'PTH'),(False,'NPTH')):
        got=drill(f'{gd}/{n}-{nm}.drl'); near=lambda q,c:any(abs(q[0]-z[0])<.02 and abs(q[1]-z[1])<.02 and abs(q[2]-z[2])<.011 for z in c)
        ok=sum(got.values())==sum(want[k].values()) and all(near(q,got) for q in want[k]) and all(near(q,want[k]) for q in got); bad+=not ok; print(('ok   ' if ok else 'FAIL '),n,nm,f'{sum(got.values())} holes, board has {sum(want[k].values())}')
    print(n,'ALL OK' if not bad else f'{bad} PROBLEMS'); sys.exit(bad>0)
