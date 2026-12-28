import json,subprocess,os
W=json.load(open('wf.json'))
def panel(x0,title,series,ymax=10,xmax=20):
    X=lambda t:x0+60+t/xmax*760; Y=lambda i:470-i/ymax*380
    o='<text x="%d" y="50" font-size="22" font-weight="600">%s</text>'%(x0+60,title)
    for i in range(0,ymax+1,2): o+='<line x1="%g" x2="%g" y1="%g" y2="%g" stroke="#ddd"/><text x="%g" y="%g" font-size="15" text-anchor="end" fill="#555">%d</text>'%(X(0),X(xmax),Y(i),Y(i),X(0)-8,Y(i)+5,i)
    for t in range(0,xmax+1,5): o+='<text x="%g" y="495" font-size="15" text-anchor="middle" fill="#555">%d</text>'%(X(t),t)
    o+='<line x1="%g" x2="%g" y1="%g" y2="%g" stroke="#888" stroke-dasharray="6 5"/><text x="%g" y="%g" font-size="14" text-anchor="end" fill="#555">5 A target</text>'%(X(0),X(xmax),Y(5),Y(5),X(xmax),Y(5)+18)
    o+='<text x="%g" y="522" font-size="15" text-anchor="middle" fill="#555">Time after switch-on (µs)</text><text x="%g" y="75" font-size="15" fill="#555">Amps per channel</text>'%(X(xmax/2),X(0)-40)
    for k,(key,name,c) in enumerate(series):
        p=' '.join('%.1f,%.1f'%(X(t),Y(max(0,min(ymax,i)))) for t,i in zip(*W[key]) if 0<=t<=xmax)
        o+='<polyline points="%s" fill="none" stroke="%s" stroke-width="2.5"/><rect x="%g" y="%d" width="22" height="4" fill="%s"/><text x="%g" y="%d" font-size="16">%s</text>'%(p,c,X(xmax)-260,92+24*k,c,X(xmax)-230,99+24*k,name)
    return o
s=panel(0,'Rev B as drawn: unstable',[('B1','1 channel on','#c2410c'),('B8','8 channels on','#1d4ed8')])+panel(860,'Switched gate with slow trim: stable',[('small 1ch L=1.00u','1 channel on','#c2410c'),('small 8ch L=1.00u','8 channels on','#1d4ed8')])
open('p.html','w',encoding='utf8').write('<meta charset=utf8><body style="margin:0;background:#fff"><svg width="1720" height="545" font-family="Segoe UI,Arial">%s</svg>'%s)
w=os.getcwd().replace('\\','/')
subprocess.run(["C:/Program Files/Google/Chrome/Application/chrome.exe",'--headless','--disable-gpu','--user-data-dir='+w+'/prof','--screenshot='+w+'/sim.png','--window-size=1720,545','file:///'+w+'/p.html'],capture_output=True)
