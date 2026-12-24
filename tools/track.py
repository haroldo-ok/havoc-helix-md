"""3D polygon circuits for HAVOC HELIX: closed skyway paths with loops, helixes, jumps, tunnels."""
import numpy as np
from rast import Mesh
DS=2.2; HW=7.0
# palette indices: 0 black(never used in view) 1 sky hi 2 sky mid 3 sky low 4 ground 5 ground patch 6 road A 7 road B
# 8 rumble A 9 rumble B 10 line 11 struct light 12 struct mid 13 struct dark 14 mountain light 15 mountain dark
def c(r,g,b):return r|g<<2|b<<4
THEMES=[
 dict(name='RUST CANYON',sky=[.42,.16,.0],pal=[0,c(1,2,3),c(2,3,3),c(3,3,2),c(3,2,1),c(2,1,0),c(1,1,1),c(2,2,2),c(3,0,0),c(3,3,3),c(3,3,0),c(3,2,0),c(2,1,1),c(1,0,0),c(3,1,0),c(1,1,0)]),
 dict(name='NEON DOCKS',sky=[.42,.16,.0],pal=[0,c(0,0,1),c(1,0,1),c(2,0,2),c(0,1,1),c(0,0,2),c(0,0,0)|c(1,1,1),c(1,1,2),c(3,0,2),c(0,3,3),c(3,3,0),c(1,2,3),c(0,1,2),c(0,0,1),c(1,0,2),c(0,0,0)]),
 dict(name='GLACIER WORKS',sky=[.42,.16,.0],pal=[0,c(0,1,2),c(1,2,3),c(2,3,3),c(3,3,3),c(2,2,3),c(1,1,2),c(1,2,2),c(3,1,0),c(3,3,0),c(3,3,3),c(3,2,1),c(2,1,1),c(1,0,1),c(2,3,3),c(1,1,3)]),
]
# segment codes: S n | C n deg | H n dy | L n side | K n dir | J (ramp,gap,land,height) ; flags: 't' tunnel 'g' gates 'o' open edges
TRACKS=[
 [('S',18,'g'),('C',34,90,''),('S','a',''),('H',22,9,''),('L',50,1,''),('S',10,''),('C',30,60,'o'),('C',26,-60,''),('S',12,'t'),('C',36,90,'t'),
  ('S',10,''),('J',8,9,9,3.5),('S','b',''),('K',52,1,''),('C',36,90,''),('S','d','g'),('H',24,-9,''),('C',34,90,'o'),('S','c','')],
 [('S',18,'g'),('H',18,8,''),('K',50,-1,''),('S','a',''),('C',30,-90,''),('C',36,110,'o'),('S',10,'t'),('C',30,70,'t'),('S','b',''),('L',50,1,''),('S',8,''),
  ('C',34,90,''),('J',8,10,9,4),('S','e',''),('C',26,-50,'o'),('C',26,50,'o'),('S',8,''),('C',34,90,''),('S','c','t'),('H',20,-8,''),('C',36,90,''),('S','d','')],
 [('S',18,'g'),('C',30,100,''),('H',16,7,''),('L',46,1,''),('S',6,''),('L',46,1,''),('S','a','o'),('C',30,-100,'o'),('C',36,90,''),('J',8,11,9,4.5),('S',6,'g'),('C',30,90,'t'),
  ('S','b','t'),('K',46,1,''),('S',6,''),('K',46,-1,''),('S','c',''),('C',34,90,'o'),('H',20,-7,''),('S','e',''),('C',30,90,''),('S','d','')],
]
def sm(t):return t*t*(3-2*t)
def path(segs,n):
    P=[];U=[];FL=[];CV=[]; p=np.zeros(3);h=0.;up=np.array([0,1.,0])
    def put(q,u,fl,cv=0.):P.append(q.copy());U.append(u);FL.append(fl);CV.append(cv)
    for s in segs:
        k=s[0];f=lambda:np.array([np.sin(h),0,np.cos(h)]);r=lambda:np.array([np.cos(h),0,-np.sin(h)])
        m=n.get(s[1],s[1]) if isinstance(s[1],str) else s[1]
        if k=='S':
            for i in range(m):put(p,up,s[2]);p=p+f()*DS
        elif k=='C':
            for i in range(m):
                e=min(1,min(i,m-1-i)/6.);d=np.radians(s[2]);w=e/ sum(min(1,min(j,m-1-j)/6.) for j in range(m))
                b=-np.sign(d)*sm(e)*min(.5,abs(d)/m*9.); put(p,up*np.cos(b)+(-r())*np.sin(b),s[3],e*np.degrees(d)/m)
                h+=d*w;p=p+f()*DS
        elif k=='H':
            y0=p[1]
            for i in range(m):put(p,up,s[3]);p=p+f()*DS;p[1]=y0+s[2]*sm((i+1)/m)
        elif k=='L':
            a=p.copy();R=m*DS/(2*np.pi);F=f();S=r()*s[2]
            for i in range(m):
                t=2*np.pi*i/m;q=a+F*(R*np.sin(t)+0*t)+up*R*(1-np.cos(t))+S*16.5*sm(i/m);put(q,up*np.cos(t)-F*np.sin(t),'L')
            p=a+S*16.5
        elif k=='K':
            a=p.copy();F=f();S=r()*s[2];H=5.5
            for i in range(m):
                t=2*np.pi*sm(i/m)*.6+2*np.pi*(i/m)*.4;put(a+F*DS*i+up*H*(1-np.cos(t))+S*H*np.sin(t),up*np.cos(t)-S*np.sin(t),'K')
            p=a+F*DS*m
        elif k=='J':
            _,a,g,l,H=s;y0=p[1]
            for i in range(a+g+l):
                if i<a:y=H*(i/a)**2*.7;fl='r'
                elif i<a+g:x=(i-a)/g;y=H*.7+H*1.6*x*(1-x)*1.6;fl='J'
                else:y=H*.7*(1-sm((i-a-g)/l));fl='l'
                q=p.copy();q[1]=y0+y;put(q,up,fl);p=p+f()*DS
    return np.array(P),np.array(U),FL,np.array(CV),p,h
def solve(segs):
    names=[s[1] for s in segs if s[0]=='S' and isinstance(s[1],str)]
    base={k:0 for k in names};*_,e0,h=path(segs,base);D=[]
    for k in names:
        b=dict(base);b[k]=1;D.append(path(segs,b)[4]-e0)
    D=np.array(D);best=None
    lo=4;rng=np.arange(lo,130,3 if len(names)<5 else 5)
    G=np.array(np.meshgrid(*[rng]*len(names),indexing='ij')).reshape(len(names),-1).T
    E=e0[None]+G@D; err=np.hypot(E[:,0],E[:,2])+G.sum(1)*.12
    b=G[np.argmin(err)];return dict(zip(names,map(int,b))),h
class Track:
    def __init__(s,idx):
        s.theme=THEMES[idx];segs=TRACKS[idx];n,h=solve(segs)
        P,U,FL,CV,e,h=path(segs,n);N=len(P);s.N=N;s.err=e;s.heading=np.degrees(h);s.free=n
        P=P-np.outer(np.arange(N)/N,e);P[:,1]+=11
        # smooth
        def smooth(A,it):
            for _ in range(it):A=(np.roll(A,1,0)+2*A+np.roll(A,-1,0))/4
            return A
        s.P=smooth(P,3);U=smooth(U,4)
        F=np.roll(s.P,-1,0)-np.roll(s.P,1,0);F/=np.linalg.norm(F,axis=1)[:,None]
        U=U-F*(U*F).sum(1)[:,None];U/=np.linalg.norm(U,axis=1)[:,None]
        s.F=F;s.U=U;s.R=np.cross(U,F);s.FL=FL;s.CV=smooth(CV,2)
        s.build(idx)
    def at(s,i,x,y):i%=s.N;return s.P[i]+s.R[i]*x+s.U[i]*y
    def build(s,idx):
        m=Mesh();N=s.N;rs=np.random.RandomState(5+idx)
        for i in range(N):
            if s.FL[i]=='J':continue
            j=i+1;A=lambda x,y=0:s.at(i,x,y);B=lambda x,y=0:s.at(j,x,y)
            Q=lambda x0,x1,c,y0=0,y1=0:m.quad(A(x0,y0),A(x1,y1),B(x1,y1),B(x0,y0),c)
            rd=6 if (i//6)%2 else 7; ru=8 if (i//3)%2 else 9
            if i<3: # start grid chequers
                for k in range(8):Q(-HW+k*HW/4,-HW+(k+1)*HW/4,9 if (k+i)%2 else 13)
            else:
                w=1.0
                Q(-HW,-HW+w,ru);Q(HW-w,HW,ru)
                if s.FL[i]=='r':
                    Q(-HW+w,HW-w,10 if i%4<2 else 8)
                elif s.FL[i] in('K','L'):
                    Q(-HW+w,-1.2,rd);Q(1.2,HW-w,rd);Q(-1.2,1.2,10 if (i//3)%2 else rd)
                elif (i//3)%2:Q(-HW+w,-.35,rd);Q(-.35,.35,10);Q(.35,HW-w,rd)
                else:Q(-HW+w,HW-w,rd)
            m.quad(A(-HW,-.9),A(HW,-.9),B(HW,-.9),B(-HW,-.9),13 if i%4 else 12)   # underside
            for k in(-1,1):m.quad(A(k*HW,0),A(k*HW,-.9),B(k*HW,-.9),B(k*HW,0),12)
            if 'o' not in s.FL[i]:                       # barrier walls
                for k in(-1,1):
                    m.quad(A(k*HW,0),A(k*HW,1.1),B(k*HW,1.1),B(k*HW,0),11 if k<0 else 12)
            if 't' in s.FL[i]:                           # tunnel ribs/panels
                c=(11,12) if (i//4)%2 else (12,13)
                pts=[(-HW,0),(-HW,5.2),(-HW+2.6,7.6),(HW-2.6,7.6),(HW,5.2),(HW,0)]
                for q in range(5):
                    a,b=pts[q],pts[q+1];m.quad(A(*a),A(*b),B(*b),B(*a),(c[0],c[1],13,c[1],c[1])[q] if q!=2 else (10 if i%8==0 else 13))
            if 'g' in s.FL[i] and i%9==4 or i==1:        # gates
                ax=np.array([s.R[i],s.U[i],s.F[i]])
                for k in(-1,1):m.box(s.at(i,k*(HW+.8),3.6),(1.2,9,1.2),(11,12,11),ax)
                m.box(s.at(i,0,8.6),(HW*2+3,2.2,1.),(11,12,8 if i!=1 else 9),ax)
                if i==1:
                    for k in range(7):m.box(s.at(i,-6+k*2,8.6),(1,1.1,1.2),(13,13,13),ax)
            if s.FL[i]=='L' or s.FL[i]=='K':
                pass
            elif i%14==0 and s.U[i][1]>.8 and s.P[i][1]>2:   # pylons
                p=s.at(i,0,-.9);clear=True
                d=s.P-p;dd=np.hypot(d[:,0],d[:,2]);far=np.abs((np.arange(N)-i+N//2)%N-N//2)>12
                if not ((dd<10)&far&(s.P[:,1]<p[1])).any():m.box((p[0],p[1]/2,p[2]),(2.4,p[1],2.4),(12,(12,13),12))
            if abs(s.CV[i])>1.6 and i%7==0 and 't' not in s.FL[i]:  # chevron boards on the outside of bends
                k=-np.sign(s.CV[i]);ax=np.array([s.R[i],s.U[i],s.F[i]])
                m.box(s.at(i,k*(HW+2.2),2.6),(3.2,2.6,.4),(10,10,10),ax);m.box(s.at(i,k*(HW+2.2),2.6),(1.1,2.6,.6),(8,8,8),ax)
        # ground patches + scenery
        lo=s.P.min(0)-90;hi=s.P.max(0)+90
        def dist(x,z):return np.hypot(s.P[:,0]-x,s.P[:,2]-z).min()
        for gx in np.arange(lo[0],hi[0],38):
            for gz in np.arange(lo[2],hi[2],38):
                x=gx+rs.uniform(-9,9);z=gz+rs.uniform(-9,9);w,d=rs.uniform(6,13,2)
                m.quad((x-w,0,z-d),(x+w,0,z-d*.6),(x+w*.8,0,z+d),(x-w*.7,0,z+d*.7),5)
                q=dist(x+17,z+17)
                if q>15 and rs.rand()<.5:s.prop(m,x+17,z+17,rs,idx,q)
        cen=(lo+hi)/2;rad=np.hypot(*(hi-lo)[[0,2]])*.5+130;k=26
        for a in range(k):
            t=2*np.pi*(a+rs.uniform(-.2,.2))/k;x=cen[0]+rad*np.cos(t);z=cen[2]+rad*np.sin(t);H=rs.uniform(22,75);w=rs.uniform(40,75)
            tx,tz=-np.sin(t),np.cos(t);ap=(x+tx*rs.uniform(-10,10),H,z+tz*8)
            if idx==0: # mesas
                f=.55;A=(x-tx*w,0,z-tz*w);B=(x+tx*w,0,z+tz*w);Cc=(x+tx*w*f,H,z+tz*w*f);D=(x-tx*w*f,H,z-tz*w*f);M=(x+tx*w*.25,0,z+tz*w*.25);M2=(x+tx*w*.2,H,z+tz*w*.2)
                m.quad(A,M,M2,D,14);m.quad(M,B,Cc,M2,15)
            elif idx==1:
                for q in range(3):
                    o=(q-1)*w*.55;hh=H*rs.uniform(.5,1.3);m.quad((x+tx*(o-14),0,z+tz*(o-14)),(x+tx*(o+14),0,z+tz*(o+14)),(x+tx*(o+14),hh,z+tz*(o+14)),(x+tx*(o-14),hh,z+tz*(o-14)),14 if q%2 else 15)
            else:
                m.tri((x-tx*w,0,z-tz*w),(x,0,z),ap,14);m.tri((x,0,z),(x+tx*w,0,z+tz*w),ap,15)
        s.T,s.C=m.arr()
    def prop(s,m,x,z,rs,idx,q):
        if idx==0:
            if rs.rand()<.5:h=rs.uniform(5,16);w=rs.uniform(3,6);m.box((x,h/2,z),(w,h,w),(14,(14,15),15));m.box((x,h,z),(w*1.5,2,w*1.5),(11,(14,15),14))
            else:
                h=14;m.box((x,h/2,z),(1.2,h,1.2),(12,(12,13),12));m.box((x,h,z),(6,4,6),(11,(11,12),12)) # water tower
        elif idx==1:
            h=rs.uniform(8,34);w=rs.uniform(5,9);m.box((x,h/2,z),(w,h,w),(12,(12,13),12))
            for k in range(int(h//7)):m.box((x,4+k*7,z),(w+.3,1.6,w+.3),(10,(8,9) if rs.rand()<.5 else (10,8),9))
        else:
            if rs.rand()<.6:
                h=rs.uniform(7,17);w=h*.33
                for a,b in(((-w,-w),(w,-w)),((w,-w),(w,w)),((w,w),(-w,w)),((-w,w),(-w,-w))):m.tri((x+a[0],0,z+a[1]),(x+b[0],0,z+b[1]),(x,h,z),14 if a[1]+b[0]>0 else 15)
            else:h=rs.uniform(8,18);m.box((x,h/2,z),(8,h,8),(11,(11,12),12));m.box((x,h+2,z),(3,5,3),(12,(12,13),13))
CAMBACK=8.0;CAMH=3.6;FOC=112.;W,H=256,144;CX,CY=128.,62.
def cam(t,p):
    """camera for position p (int): behind and above the road at p, in the road's own frame"""
    def lerp(A,x):
        i=int(np.floor(x));f=x-i;return A[i%t.N]*(1-f)+A[(i+1)%t.N]*f
    b=CAMBACK/DS
    c0=lerp(t.P,p-b);u=lerp(t.U,p-b*.4);u/=np.linalg.norm(u);base=c0+u*CAMH
    at=lerp(t.P,p+3.5)+lerp(t.U,p+3.5)*1.3
    # keep the car anchor fixed: aim blends chord and tangent
    f=at-base;f/=np.linalg.norm(f);r=np.cross(u,f);r/=np.linalg.norm(r)
    return np.concatenate([base,r,np.cross(f,r),f])
