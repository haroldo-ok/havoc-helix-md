import sys,numpy as np
from track import *;from encode import *
from PIL import Image
from prev import rgb
i=int(sys.argv[1]);mu=int(sys.argv[2]);cap=int(sys.argv[3]);fr=np.load(f'../gen/f{i}.npy');E=Enc(int(sys.argv[6]));E.frame(fr[0],0,0,999,10**9)
sl=np.zeros((256,64),np.uint8);sl[:16]=np.arange(16)[:,None];nt=np.zeros(576,np.int32);er=[];sheet=[]
pal=np.array(rgb(THEMES[i]['pal']),np.uint8);R=[];C=[]
for f in range(1,len(fr)):
    u,a,b,e=E.frame(fr[f],f,4,mu,cap);er.append(e);r=nruns(a,b);R.append(len(r));C.append(sum(x[1] for x in r))
    if f==1:
        import ctypes;x=np.zeros(576,np.int32);L.enc_get(P(x),P(sl));sl=sl.copy()
    for s,p in u:sl[s]=p
    if f>=int(sys.argv[4]) and len(sheet)<12 and (f-int(sys.argv[4]))%int(sys.argv[5])==0:sheet.append(np.vstack([pal[fr[f]],pal[show(b,sl)]]))
print('err',np.mean(er),'runs',np.mean(R),max(R),'cells',np.mean(C),max(C))
Image.fromarray(np.vstack([np.hstack(sheet[k:k+4]) for k in (0,4,8)])).save('../shots/rec.png')
