import ctypes,numpy as np,os
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'librast.so'))
def P(a):return a.ctypes.data_as(ctypes.c_void_p)
F=ctypes.c_float
def render(T,C,cam,f,cx,cy,W,H,ss,sth=(),scol=()):
    T=np.ascontiguousarray(T,np.float32);C=np.ascontiguousarray(C,np.uint8)
    cam=np.ascontiguousarray(cam,np.float32);s=np.array(sth or [0],np.float32);sc=np.array(scol or [0],np.uint8)
    o=np.zeros((H,W),np.uint8);z=np.zeros((H,W),np.float32)
    L.render(P(T),P(C),len(T),P(cam),F(f),F(cx),F(cy),W,H,ss,P(s),P(sc),len(scol),P(o),P(z))
    return o,z
def look(pos,at,up=(0,1,0)):
    pos=np.array(pos,float);f=np.array(at,float)-pos;f/=np.linalg.norm(f)
    r=np.cross(up,f);r/=np.linalg.norm(r);return np.concatenate([pos,r,np.cross(f,r),f])
class Mesh:
    def __init__(s):s.t=[];s.c=[]
    def quad(s,a,b,c,d,col):
        s.t+=[(*a,*b,*c),(*a,*c,*d)];s.c+=[col,col]
    def tri(s,a,b,c,col):s.t.append((*a,*b,*c));s.c.append(col)
    def box(s,c,sz,cols,ax=None):
        """cols: (top, x-sides, z-sides[, bottom]); ax: 3x3 rows right,up,fwd"""
        A=np.eye(3) if ax is None else np.array(ax);c=np.array(c,float);h=np.array(sz)/2.
        p=lambda x,y,z:c+A[0]*x*h[0]+A[1]*y*h[1]+A[2]*z*h[2]
        t,sx,sz_=cols[:3];b=cols[3] if len(cols)>3 else sz_
        s.quad(p(-1,1,-1),p(1,1,-1),p(1,1,1),p(-1,1,1),t);s.quad(p(-1,-1,-1),p(1,-1,-1),p(1,-1,1),p(-1,-1,1),b)
        for k in(-1,1):
            s.quad(p(k,-1,-1),p(k,1,-1),p(k,1,1),p(k,-1,1),sx if np.isscalar(sx) else sx[(k+1)//2]);s.quad(p(-1,-1,k),p(1,-1,k),p(1,1,k),p(-1,1,k),sz_)
    def arr(s):return np.array(s.t,np.float32).reshape(-1,9),np.array(s.c,np.uint8)
