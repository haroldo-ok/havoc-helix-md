import numpy as np,ctypes,os
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libenc.so'))
P=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def cells(o):h,w=o.shape;return o.reshape(h//8,8,w//8,8).swapaxes(1,2).reshape(-1,64).copy()
def nruns(a,b):
    """runs [cell,count]; gaps of <=2 unchanged cells on a row are rewritten rather than re-addressed"""
    r=[]
    for c in np.nonzero(a!=b)[0].tolist():
        if r and r[-1][0]//32==c//32 and c-(r[-1][0]+r[-1][1])<=2:r[-1][1]=c-r[-1][0]+1
        else:r.append([c,1])
    return r
def planar(t):
    t=t.reshape(8,8);o=bytearray()
    for y in range(8):
        for p in range(4):o.append(sum(((int(t[y,x])>>p)&1)<<(7-x) for x in range(8)))
    return bytes(o)
class Enc:
    def __init__(s,nslots=256):L.enc_init(nslots);s.nt=np.zeros(576,np.int32)
    def frame(s,o,fno,th,maxup,cap):
        t=cells(o);us=np.zeros(600,np.int32);up=np.zeros((600,64),np.uint8);nt=np.zeros(576,np.int32);e=ctypes.c_int()
        n=L.enc_frame(P(t),fno,th,maxup,cap,P(us),P(up),P(nt),ctypes.byref(e))
        old=s.nt;s.nt=nt;return list(zip(us[:n].tolist(),up[:n])),old,nt,e.value/(576*64)

def show(nt,slots):
    o=np.zeros((576,8,8),np.uint8)
    for c in range(576):
        t=slots[nt[c]&255].reshape(8,8)
        if nt[c]&256:t=t[:,::-1]
        if nt[c]&512:t=t[::-1]
        o[c]=t
    return o.reshape(18,32,8,8).swapaxes(1,2).reshape(144,256)
