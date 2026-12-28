# Draws front and back of each board from the Gerbers. Called by make_gerbers.sh
import sys,re; from PIL import Image,ImageDraw
W=sys.argv[1]
for d,n in(('main_board','EDM_Power'),('addon_2ch_board','addon_2ch'),('ignition_board','ignition'),('control_board','control')):
    L=lambda x:Image.open(f'{W}/ref/{d}/{n}-{x}-gerber.png'); out=[]
    for s in 'FB':
        c,m,k=L(s+'_Cu'),L(s+'_Mask'),L(s+'_Silkscreen'); i=Image.new('RGB',c.size,(18,70,40)); i.paste((40,125,70),mask=c); g=Image.new('RGB',c.size,(205,190,130)); i.paste(g,mask=Image.composite(c,Image.new('L',c.size,0),m)); i.paste((245,245,245),mask=k); dr=ImageDraw.Draw(i)
        for f in('PTH','NPTH'):
            t=open(f'gerbers/{d}/{n}-{f}.drl').read(); T=dict(re.findall(r'^T(\d+)C([\d.]+)',t,re.M)); q=None
            for l in t.splitlines():
                if re.fullmatch(r'T\d+',l): q=l[1:]
                z=re.fullmatch(r'X([\d.]+)Y-([\d.]+)',l)
                if z and q: x,y,r=float(z[1])*20,float(z[2])*20,float(T[q])*10; dr.ellipse([x-r,y-r,x+r,y+r],fill=(0,0,0))
        out.append(i if s=='F' else i.transpose(Image.FLIP_LEFT_RIGHT))
    w,h=out[0].size; a=Image.new('RGB',(2*w+40,h),'white'); a.paste(out[0],(0,0)); a.paste(out[1],(w+40,0)); a.resize((a.width//2,a.height//2),Image.LANCZOS).save(f'gerbers/{d}_preview.png')
