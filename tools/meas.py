import sys,numpy as np,time
from track import *;from rast import render;from encode import *
import os
for i in range(3):
    fn=f'../gen/f{i}.npy'
    if not os.path.exists(fn):
        t=Track(i);np.save(fn,np.array([render(t.T,t.C,cam(t,p),FOC,CX,CY,W,H,3,t.theme['sky'],[1,2,3,4])[0] for p in range(t.N)]))
    fr=np.load(fn)
    for th,mu,cap in((3,48,10000),(5,40,10000),(5,56,10000)):
        E=Enc(int(sys.argv[1]));U=[];er=[];by=0;nc=np.zeros(17,int);C=[];R=[]
        E.frame(fr[0],0,0,999,10**9)
        for f in range(1,len(fr)):
            u,a,b,e=E.frame(fr[f],f,th,mu,cap);r=nruns(a,b);U.append(len(u));er.append(e);C.append((a!=b).sum());R.append(len(r))
            for s,p in u:nc[len(np.unique(p))]+=1
            by+=sum(10 if len(np.unique(p))==2 else 34 for s,p in u)+sum(2+x[1] for x in r)+2
        print(i,th,mu,'up %.1f/%d'%(np.mean(U),max(U)),'err %.2f%% p95 %.2f max %.2f'%(100*np.mean(er),100*np.percentile(er,95),100*max(er)),'cells %.0f/%d runs %.0f/%d'%(np.mean(C),max(C),np.mean(R),max(R)),'KB',by//1024,'ncol',nc[:7])
