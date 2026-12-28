import re
LIB="C:/Program Files/KiCad/10.0/share/kicad/symbols/"
class S(str): pass   # quoted string
def parse(t):
    st=[[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)',t):
        if m.group(2)=='(': st.append([])
        elif m.group(2)==')': x=st.pop(); st[-1].append(x)
        elif m.group(3) is not None: st[-1].append(m.group(3))
        else: st[-1].append(S(m.group(1)))
    return st[0][0]
def dump(x,d=0):
    if isinstance(x,S): return '"'+str(x)+'"'
    if isinstance(x,str): return x
    if all(not isinstance(i,list) for i in x): return '('+' '.join(dump(i) for i in x)+')'
    o='('; first=True
    for i in x:
        if isinstance(i,list): o+='\n'+'\t'*(d+1)+dump(i,d+1)
        else: o+=('' if first else ' ')+dump(i)
        first=False
    return o+'\n'+'\t'*d+')'
_c={}
def lib(n):
    if n not in _c: _c[n]={str(s[1]):s for s in parse(open(LIB+n+'.kicad_sym',encoding='utf8').read()) if isinstance(s,list) and s[0]=='symbol'}
    return _c[n]
import copy
def sym(l,n):
    s=copy.deepcopy(lib(l)[n]); e=[i for i in s if isinstance(i,list) and i[0]=='extends']
    if e:
        b=sym(l,str(e[0][1])); bn=str(e[0][1])
        props={str(i[1]):i for i in s if isinstance(i,list) and i[0]=='property'}
        out=[]
        for i in b:
            if isinstance(i,list) and i[0]=='property' and str(i[1]) in props: i=props.pop(str(i[1]))
            if isinstance(i,list) and i[0]=='symbol': i[1]=S(str(i[1]).replace(bn,n,1))
            out.append(i)
        k=max(j for j,i in enumerate(out) if isinstance(i,list) and i[0]=='property')+1
        out[k:k]=list(props.values()); out[1]=S(n); s=out
    return s
def pins(s):
    r=[]
    for u in s:
        if isinstance(u,list) and u[0]=='symbol':
            for p in u:
                if isinstance(p,list) and p[0]=='pin':
                    g=lambda k:[q for q in p if isinstance(q,list) and q[0]==k][0]
                    r.append((str(g('number')[1]),str(g('name')[1]),p[1],float(g('at')[1]),float(g('at')[2]),str(u[1]).split('_')[-2]))
    return r
