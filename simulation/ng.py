import ctypes as C,os,re
B="C:/Program Files/KiCad/10.0/bin"; os.add_dll_directory(B); os.environ['SPICE_LIB_DIR']="C:/Program Files/KiCad/10.0/share/ngspice"
L=C.CDLL(B+"/ngspice.dll"); log=[]
SC=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int,C.c_void_p); CE=C.CFUNCTYPE(C.c_int,C.c_int,C.c_bool,C.c_bool,C.c_int,C.c_void_p)
_a=SC(lambda s,i,u:(log.append(s.decode(errors='replace')),0)[1]); _b=SC(lambda s,i,u:0); _c=CE(lambda *a:0)
class V(C.Structure): _fields_=[('n',C.c_char_p),('t',C.c_int),('f',C.c_short),('r',C.POINTER(C.c_double)),('c',C.c_void_p),('l',C.c_int)]
L.ngGet_Vec_Info.restype=C.POINTER(V); L.ngSpice_Init(_a,_b,_c,None,None,None,None)
def cmd(s): return L.ngSpice_Command(s.encode())
def run(net,vecs):
    log.clear(); cmd('destroy all'); lines=net.strip().split('\n'); A=(C.c_char_p*(len(lines)+1))(*[l.encode() for l in lines],None)
    if L.ngSpice_Circ(A): raise RuntimeError('\n'.join(log[-15:]))
    cmd('run'); o={}
    for v in vecs:
        p=L.ngGet_Vec_Info(v.encode())
        if not p or not p.contents.l: raise RuntimeError(v+'\n'+'\n'.join(log[-25:]))
        o[v]=p.contents.r[:p.contents.l]
    cmd('remcirc'); return o
