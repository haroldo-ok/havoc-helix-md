import numpy as np
from rast import Mesh,render,look
BLK,DG,MG,WH,RED,DRED,BLU,DBLU,YEL,ORG,GRN,DGRN,MAG,CYA,LG=range(1,16)
def c(r,g,b):return r|g<<2|b<<4
SPAL=[0,0,c(1,1,1),c(2,2,2)&~0|0,c(3,3,3),c(3,0,0),c(1,0,0),c(0,1,3),c(0,0,2),c(3,3,0),c(3,1,0),c(0,3,0),c(0,1,0),c(3,0,3),c(0,3,3),c(2,2,3)]
def frus(m,z0,z1,y0,y1,bw,tw,tz0,tz1,top,side,rear,front=None,cx=0,sided=None):
    """tapered block: bottom half-width bw over z0..z1, top half-width tw over tz0..tz1"""
    b=[(cx-bw,y0,z0),(cx+bw,y0,z0),(cx+bw,y0,z1),(cx-bw,y0,z1)];t=[(cx-tw,y1,tz0),(cx+tw,y1,tz0),(cx+tw,y1,tz1),(cx-tw,y1,tz1)]
    m.quad(*t,top);m.quad(b[0],b[1],t[1],t[0],rear);m.quad(b[2],b[3],t[3],t[2],front if front is not None else rear)
    m.quad(b[3],b[0],t[0],t[3],side);m.quad(b[1],b[2],t[2],t[1],sided if sided is not None else side)
def wheel(m,x,z,w,r,hub=MG):
    k=8;P=[(np.cos(2*np.pi*(i+.5)/k)*r,np.sin(2*np.pi*(i+.5)/k)*r) for i in range(k)]
    for s in(-1,1):
        for i in range(1,k-1):m.tri((x+s*w/2,r+P[0][1],z+P[0][0]),(x+s*w/2,r+P[i][1],z+P[i][0]),(x+s*w/2,r+P[i+1][1],z+P[i+1][0]),DG)
        m.box((x+s*w/2,r,z),(.06,r*.8,r*.8),(hub,hub,hub))
    for i in range(k):
        a,b=P[i],P[(i+1)%k];m.quad((x-w/2,r+a[1],z+a[0]),(x+w/2,r+a[1],z+a[0]),(x+w/2,r+b[1],z+b[0]),(x-w/2,r+b[1],z+b[0]),BLK if i%2 else DG)
def car(kind,L,D,A=WH):
    m=Mesh()
    m.quad((-1.1,.02,-1.45),(1.1,.02,-1.45),(1.1,.02,1.4),(-1.1,.02,1.4),BLK)
    if kind==0:   # MANTIS: open-wheel wedge with tall twin-boom wing
        for s in(-1,1):wheel(m,s*.78,-.85,.46,.42);wheel(m,s*.74,.95,.34,.32)
        frus(m,-1.25,1.5,.2,.62,.52,.42,-1.1,.7,L,D,D);frus(m,-.95,.35,.6,1.02,.36,.22,-.75,-.1,A,CYA,DG,CYA)
        for s in(-1,1):frus(m,-.75,.45,.22,.6,.2,.16,-.65,.3,L,D,D,cx=s*.62);m.box((s*.6,.95,-1.25),(.1,.8,.3),(D,D,D))
        m.box((0,1.38,-1.3),(1.9,.12,.5),(L,D,A));m.box((0,.42,-1.28),(.5,.2,.1),(RED,RED,RED));m.box((0,1.28,-1.56),(1.9,.1,.02),(D,D,D))
    elif kind==1: # ANVIL: slab-sided hauler with roll cage and stacks
        for s in(-1,1):wheel(m,s*.8,-.8,.4,.46);wheel(m,s*.8,.85,.4,.46)
        frus(m,-1.35,1.35,.32,.85,.86,.8,-1.3,1.2,L,D,D);frus(m,-.3,.75,.85,1.5,.7,.52,-.2,.4,L,CYA,CYA,CYA)
        m.box((0,1.16,-.33),(.9,.3,.04),(DG,DG,DG));m.box((0,.88,-.85),(1.3,.06,.8),(DG,DG,DG))
        for s in(-1,1):m.box((s*.62,1.35,-.42),(.16,1.1,.16),(WH,MG,LG));m.box((s*.66,.66,-1.36),(.26,.2,.06),(RED,RED,RED))
        m.box((0,.36,-1.4),(1.6,.16,.1),(LG,MG,LG));m.box((0,.66,-1.36),(.6,.2,.04),(A,A,A))
    else:         # COMET: teardrop with centre fin and side turbines
        for s in(-1,1):
            wheel(m,s*.7,-.7,.34,.36);wheel(m,s*.66,.9,.3,.34)
            frus(m,-1.4,.3,.34,.82,.24,.17,-1.35,-.1,A,D,DG,cx=s*.72);m.box((s*.72,.56,-1.42),(.28,.28,.06),(ORG,ORG,YEL))
        frus(m,-1.2,1.55,.2,.66,.55,.34,-1.,.6,L,D,D);frus(m,-.8,.5,.62,1.1,.36,.18,-.55,-.1,CYA,BLU,DG,CYA)
        frus(m,-1.4,-.4,.7,1.62,.09,.05,-1.45,-1.1,L,D,L);m.box((0,.42,-1.22),(.6,.14,.06),(RED,RED,RED))
    return m.arr()
def boom(k,seed=3):
    rs=np.random.RandomState(seed);m=Mesh();r=[.75,1.15,1.35,1.4][k]
    for i in range([26,30,26,16][k]):
        v=rs.normal(size=3);v/=np.linalg.norm(v);v[1]=abs(v[1])*.9+.05;q=v*r*rs.uniform(.35,1);s=[.75,.7,.5,.32][k]*rs.uniform(.7,1.3)
        col=[[WH,YEL,YEL],[YEL,ORG,WH],[ORG,RED,DG],[DG,DRED,MG]][k][i%3];a=rs.normal(size=(3,3));a/=np.linalg.norm(a,axis=1)[:,None]
        p=[q*[1,1,1]+np.array([0,.5,0])+w*s for w in a];m.tri(*p,col);e=q+np.array([0,.5,0])-a[0]*s*.6
        m.tri(p[1],p[2],e,col)
    return m.arr()
def shot(M,W,H,ax,ay,scale,yaw,elev,roll=0,ss=5,dist=8.6):
    """render around the ground anchor (origin) at pixel (ax,ay); scale = px per unit at the origin"""
    T,C=M;y=np.radians(yaw);R=np.array([[np.cos(y),0,-np.sin(y)],[0,1,0],[np.sin(y),0,np.cos(y)]]);T=(T.reshape(-1,3)@R).reshape(-1,9)
    e=np.radians(elev);cam=look((0,np.sin(e)*dist,-np.cos(e)*dist),(0,0,0))
    if roll:
        a=np.radians(roll);r,u=cam[3:6].copy(),cam[6:9].copy();cam[3:6]=r*np.cos(a)+u*np.sin(a);cam[6:9]=u*np.cos(a)-r*np.sin(a)
    return render(T,C,cam,scale*dist,ax,ay,W,H,ss)[0]
PLAYERS=[(0,GRN,DGRN,YEL),(1,ORG,RED,WH),(2,WH,LG,BLU)]
RIVALS=[(2,RED,DRED,YEL),(0,YEL,ORG,RED),(1,BLU,DBLU,CYA),(0,MAG,DBLU,WH),(2,CYA,BLU,ORG)]
SCALE=14.
SIZES=[(1,5,2),(.84,4,2),(.69,4,2),(.53,3,1),(.44,2,1),(.37,2,1),(.30,2,1),(.22,1,1),(.17,1,1),(.12,1,1)] # scale,cols,rows(8x16)
YAWS=[-24,-11,0,11,24];ROLLS=[-32,-16,0,16,32]
def rival_views(M,sz):
    s,cw,rh=SIZES[sz];W=cw*8;H=rh*16;ay=H-3 if rh==2 else H-2;o=[]
    el=[22,20,17,14,12,11,10,9,8,8][sz]
    for r in (ROLLS if sz>=3 else [0]):
        for y in YAWS:o.append(shot(M,W,H,W/2,ay-(abs(r)*.06*s if r else 0),SCALE*s,y,el,r))
    for k in range(4):o.append(shot(boom(k),W,H,W/2,ay-1,SCALE*s*.95,0,8))
    return o
def player_views(M):
    o=[shot(M,40,32,20,28,SCALE,y,22) for y in(-13,-6,0,6,13)]+[shot(M,40,32,20,27,SCALE*.93,-13-45*k,22) for k in range(1,9)]
    return o+[shot(boom(k),40,32,20,29,SCALE,0,8) for k in range(4)]
if __name__=='__main__':
    from PIL import Image
    pal=np.array([((v&3)*85,(v>>2&3)*85,(v>>4&3)*85) for v in SPAL],np.uint8);pal[0]=(90,110,90)
    rows=[np.hstack(player_views(car(*p))) for p in PLAYERS];Wd=rows[0].shape[1]
    for r in RIVALS:
        x=[];M=car(*r)
        for sz in range(10):
            v=rival_views(M,sz)[(12 if sz>=3 else 2)];w=np.zeros((32,v.shape[1]+2),np.uint8);w[32-v.shape[0]:,:v.shape[1]]=v;x.append(w)
        for sz in(3,5):
            for q in rival_views(M,sz)[::3]:w=np.zeros((32,q.shape[1]+2),np.uint8);w[32-q.shape[0]:,:q.shape[1]]=q;x.append(w)
        x=np.hstack(x)[:,:Wd];rows.append(np.pad(x,((0,0),(0,Wd-x.shape[1]))))
    big=[np.hstack([shot(car(*p),110,80,55,62,30,a,18) for a in(-30,35,150,-140)]) for p in PLAYERS]
    big=[np.pad(b,((0,0),(0,Wd-b.shape[1]))) for b in big]
    im=Image.fromarray(pal[np.vstack(rows+big)]);im.resize((im.width*2,im.height*2),0).save('../shots/cars.png')
