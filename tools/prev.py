import sys,time,numpy as np
from PIL import Image
from track import *
from rast import render
def rgb(p):return [((v&3)*85,((v>>2)&3)*85,((v>>4)&3)*85) for v in p]
if __name__=="__main__":
  for i in range(3):
      t=Track(i);print(i,t.N,t.free,'err',t.err.round(1),'head',round(t.heading),len(t.T),'miny',t.P[:,1].min().round(1))
      D=np.linalg.norm(t.P[:,None]-t.P[None],axis=2);k=np.arange(t.N);d=np.abs((k[:,None]-k[None]+t.N//2)%t.N-t.N//2);D[d<14]=999
      a,b=np.unravel_index(D.argmin(),D.shape);print(' min self dist',D.min().round(1),a,b,t.FL[a],t.FL[b])
      pal=np.array(rgb(t.theme['pal']),np.uint8);sheet=np.zeros((5*150,4*260,3),np.uint8);s=time.time()
      for q in range(20):
          p=int(q*t.N/20);o,_=render(t.T,t.C,cam(t,p),FOC,CX,CY,W,H,3,t.theme['sky'],[1,2,3,4])
          y,x=divmod(q,4);sheet[y*150:y*150+144,x*260:x*260+256]=pal[o]
      print(' ms/frame',(time.time()-s)*50);Image.fromarray(sheet).save(f'../shots/t{i}.png')
