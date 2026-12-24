import numpy as np
from rast import Mesh,render,look
from track import *
from cars import *
from font import G,glyph
def word3d(m,txt,cx,cy,cz,s,depth,front,side,tilt=0.):
    w=len(txt)*6*s;x0=cx-w/2
    for i,ch in enumerate(txt):
        for y in range(7):
            for x in range(5):
                if G[ch][y]>>(4-x)&1:
                    px=x0+(i*6+x)*s;py=cy+(3-y)*s;m.box((px,py,cz+px*tilt),(s,s,depth),(side[0],side[1],front))
def title(T):
    """circuit world behind extruded 3D lettering; one player car in the foreground"""
    pal=list(T.theme['pal'])
    k=next(i for i in range(T.N) if T.FL[i]=='L')
    cm=cam(T,k-16);R,U,F=cm[3:6],cm[6:9],cm[9:12]
    o,_=render(T.T,T.C,cm,130.,128.,112.,256,192,3,T.theme['sky'],[1,2,3,4])
    m=Mesh();word3d(m,'HAVOC',0,3.15,20,.62,2.2,10,(8,8));word3d(m,'HELIX',0,-2.1,20,.62,2.2,9,(12,12))
    t,c=m.arr();a,_=render(t,c,look((3.2,-2.6,-2),(0,.4,20)),210.,128.,72.,256,192,4)
    sh=np.zeros_like(a);sh[3:,3:]=(a>0)[:-3,:-3];o[sh>0]=13;o[a>0]=a[a>0]
    # car, remapped to the title palette
    v=shot(car(*PLAYERS[0]),112,72,56,56,31,-24,16)
    mp={BLK:13,DG:6,MG:7,WH:9,RED:8,DRED:8,CYA:9,GRN:10,DGRN:14,YEL:9,LG:11,ORG:8,BLU:12,DBLU:5,MAG:8}
    y,x=112,72
    for j in range(72):
        for i in range(112):
            if v[j,i]:o[y+j,x+i]=mp[v[j,i]]
    o[184:192]=13
    s='PRESS BUTTON 1'
    for i,ch in enumerate(s):
        g=glyph(ch,0,13);o[184:192,72+i*8:80+i*8]=g
    return o,pal
def turntable(p):
    return [shot(car(*p),96,64,48,50,27,a,17) for a in range(0,360,30)]
def aerial(T):
    """the circuit as a broad 3D ribbon seen from the air"""
    P,R,U,N=T.P,T.R,T.U,T.N;m=Mesh();w=13
    for i in range(N):
        j=(i+1)%N
        if T.FL[i]=='J':continue
        A=lambda k,x,y=0:P[k]+R[k]*x+U[k]*y
        for x0,x1,c in((-w,-w*.62,8),(-w*.62,w*.62,10 if i>5 else 13),(w*.62,w,8)):m.quad(A(i,x0),A(i,x1),A(j,x1),A(j,x0),c)
        for k in(-1,1):m.quad(A(i,k*w),A(i,k*w,-5),A(j,k*w,-5),A(j,k*w),12)
        m.quad(A(i,-w,-5),A(i,w,-5),A(j,w,-5),A(j,-w,-5),13)
        a,b=P[i],P[j];q=R[i]*w;m.quad((a[0]-q[0],.2,a[2]-q[2]),(a[0]+q[0],.2,a[2]+q[2]),(b[0]+q[0],.2,b[2]+q[2]),(b[0]-q[0],.2,b[2]-q[2]),5)
    c=(P.max(0)+P.min(0))/2;t,cc=m.arr();best=None
    for az in (.2,.9,1.6,2.4):
        d=np.array([np.sin(az)*.75,.72,-np.cos(az)*.75])*900;cm=look(c+d,c);v=P-cm[:3];x=v@cm[3:6]/(v@cm[9:12]);y=v@cm[6:9]/(v@cm[9:12])
        f=min(136/(np.ptp(x)+.03),78/(np.ptp(y)+.03))
        if best is None or f>best[0]:best=(f,cm,(x.max()+x.min())/2,(y.max()+y.min())/2)
    f,cm,mx,my=best
    return render(t,cc,cm,f,80-mx*f,50+my*f,160,96,4,[.99,.98],[4,4,4])[0]
if __name__=='__main__':
    from PIL import Image
    rgb=lambda p:np.array([((v&3)*85,(v>>2&3)*85,(v>>4&3)*85) for v in p],np.uint8)
    Ts=[Track(i) for i in range(3)]
    o,p=title(Ts[1]);im=rgb(p)[o];print('title tiles',len(np.unique(o.reshape(24,8,32,8).swapaxes(1,2).reshape(-1,64),axis=0)))
    a=np.hstack([rgb(t.theme['pal'])[aerial(t)] for t in Ts]);tt=np.vstack([np.hstack([rgb(SPAL)[x] for x in turntable(q)[:5]]) for q in PLAYERS])
    W=max(im.shape[1],a.shape[1],tt.shape[1]);pad=lambda x:np.pad(x,((0,0),(0,W-x.shape[1]),(0,0)))
    im=Image.fromarray(np.vstack([pad(im),pad(a),pad(tt)]));im.resize((im.width*2,im.height*2),0).save('../shots/art.png')
