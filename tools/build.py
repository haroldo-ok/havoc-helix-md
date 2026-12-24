import numpy as np,os,sys
from track import *;from rast import render;from encode import *;from cars import *;from font import G,glyph;import art
MU=int(os.environ.get('MU','40'));CAP=12300;CAP1=9800;NSL=192
BANK=16384;OUT='../gen/';H_=[];C_=['#include "data.h"\n']
class Rom:
    def __init__(s):s.b=[bytearray()]
    def new(s):s.b.append(bytearray())
    def room(s):return BANK-len(s.b[-1])
    def put(s,d,fresh=False):
        if len(d)>s.room() or (fresh and s.b[-1]):s.new()
        r=(len(s.b)-1+2,0x8000+len(s.b[-1]));s.b[-1]+=d;return r
R_=Rom()
def ca(name,vals,t='unsigned char'):
    C_.append(f'const {t} {name}[]={{'+','.join(str(int(v)) for v in vals)+'};\n');H_.append(f'extern const {t} {name}[];')
def tiles_of(o):return b''.join(planar(t) for t in cells(o))
def spr(o,cols,rows):   # 8x16 sprite order + mask of non-empty columns
    d=b'';mask=0
    for r in range(rows):
        for c in range(cols):
            q=o[r*16:r*16+16,c*8:c*8+8];d+=planar(q[:8])+planar(q[8:])
            if q.any():mask|=1<<(r*cols+c)
    return d,mask
# ---- circuits -------------------------------------------------------------
OFFS=[0,1,2,3,4,6,8,11,15,20,26,34]
def side(T,p,cm,z):
    N=T.N;rec=bytearray();pr=lambda q:(lambda v:(v@cm[3:6],v@cm[6:9],v@cm[9:12]))(q-cm[:3])
    for o in OFFS:
        i=(p+o)%N;a=pr(T.P[i]);b=pr(T.P[i]+T.R[i]*HW);hid=a[2]<2 or b[2]<1.
        if not hid:
            x=CX+FOC*a[0]/a[2];y=CY-FOC*a[1]/a[2];rx=(CX+FOC*b[0]/b[2]-x)/2;ry=(CY-FOC*b[1]/b[2]-y)/2
            F=np.array([T.F[i]@cm[3:6],T.F[i]@cm[6:9],T.F[i]@cm[9:12]]);U=np.array([T.U[i]@cm[3:6],T.U[i]@cm[6:9]])
            yaw=np.degrees(np.arctan2(F[0],F[2])-np.arctan2(a[0],a[2]));roll=np.degrees(np.arctan2(U[0],U[1]))
            e=pr(T.P[i]+T.U[i]*.8);ex,ey=CX+FOC*e[0]/e[2],CY-FOC*e[1]/e[2]
            hid=not(0<=x<=255 and 0<=y<(168 if o==0 else 143)) or abs(roll)>85 or abs(yaw)>60
            if not hid and o>0 and 0<=ey<144 and 0<=ex<256:hid=z[int(ey),int(ex)]>1/e[2]*1.08
        if hid:rec+=bytes((0,0,0,0,255));continue
        yi=int(np.argmin([abs(yaw-v) for v in YAWS]));ri=int(np.argmin([abs(roll-v) for v in ROLLS]))
        rec+=bytes((int(x),int(min(y+24,190)),int(np.clip(round(rx),-120,120))&255,int(np.clip(round(ry),-120,120))&255,ri*5+yi))
    f=T.FL[p];fl=0
    if 'o' in f:fl|=1
    if f in('K','L'):fl|=2
    if f=='J':fl|=4
    if f=='r':fl|=8
    if 't' in f:fl|=16
    return bytes(rec)+bytes((int(np.clip(round(T.CV[p]*16),-120,120))&255,fl,0,0))
def runs_bytes(a,b,cap1):
    p1=bytearray();p2=bytearray();c=0
    for s,n in nruns(a,b):
        cost=115+27*n;ad=0x7800+3*64+s*2;assert ad<0x7f00
        body=bytes((ad&255,ad>>8))+bytes((b[s:s+n]&255).astype(np.uint8))
        if c+cost<=cap1 and not p2:p1+=bytes((128-4*n if n<32 else 0x80,))+body if n<32 else b'';c+=cost
        else:p2+=bytes((n,))+body
        if n==32 and not p2:  # full row: split so the jump offset never hits 0
            p1+=bytes((128-4*16,))+body[:2]+body[2:18]+bytes((128-4*16,(ad+32)&255,(ad+32)>>8))+body[18:]
    return bytes(p1)+b'\0'+bytes(p2)+b'\0'
def emit(rec_up,nta,ntb):
    for s,t in rec_up:
        if R_.room()<34:R_.b[-1].append(0xFE);R_.b[-1]+=b'\0'*R_.room();R_.new()
        R_.b[-1]+=bytes((s,))+planar(t)
    nt=runs_bytes(nta,ntb,CAP1)
    if R_.room()<len(nt)+2:R_.b[-1].append(0xFE);R_.b[-1]+=b'\0'*R_.room();R_.new()
    R_.b[-1]+=b'\xff'+nt
def model():
    x=np.zeros(576,np.int32);s=np.zeros((256,64),np.uint8);L.enc_get(P(x),P(s));return x.copy(),s.copy()
def seam(nt,sl,ntB,slB,E):
    """walk VRAM from the end-of-lap state to the start-of-lap state without ever touching a tile that is on screen"""
    used=sorted(set(ntB.tolist())-set(range(16)));steps=[];nt=nt.copy();sl=sl.copy()
    for it in range(40):
        ok={s for s in range(NSL) if s<16 or (s in used and (sl[s]==slB[s]).all())}
        if (nt==ntB).all() and all(s in ok for s in used):break
        shown=set(nt.tolist());pend=[s for s in used if s not in ok];up=[(s,slB[s]) for s in pend if s not in shown][:MU]
        for s,t in up:sl[s]=t;ok.add(s)
        new=nt.copy();okl=np.array(sorted(ok));want=[]
        for c in range(576):
            if new[c]==ntB[c] and ntB[c] in ok:continue
            if ntB[c] in ok:want.append((0,c,int(ntB[c])))
            elif new[c] not in ok:
                d=(sl[okl]!=slB[ntB[c]]).sum(1);want.append((1,c,int(okl[d.argmin()])))
        cost=0;last=-9
        for _,c,v in sorted(want):
            k=142 if c!=last+1 or c%32==0 else 27
            if cost+k>CAP:break
            cost+=k;last=c;new[c]=v
        steps.append((up,nt,new));nt=new
    else:raise SystemExit('seam did not converge')
    return steps
TR=[]
Ts=[Track(i) for i in range(3)]
for i,T in enumerate(Ts):
    fr=[];sd=[]
    for p in range(T.N):
        cm=cam(T,p);o,z=render(T.T,T.C,cm,FOC,CX,CY,W,H,3,T.theme['sky'],[1,2,3,4]);fr.append(o);sd.append(side(T,p,cm,z))
    # position 0's table doubles as the start grid view; frames hide nothing at depth 0
    fr=np.array(fr);np.save(OUT+f'f{i}.npy',fr)
    E=Enc(NSL);E.frame(fr[0],0,0,999,10**9);L.enc_keep_only_shown();ntB,slB=model()
    init=R_.put(b''.join(planar(t) for t in slB[:NSL])+bytes(ntB.astype(np.uint8)))
    R_.new() if R_.room()<200 else None
    st=(len(R_.b)+1,0x8000+len(R_.b[-1]));er=[];up=[]
    for f in range(1,T.N):
        u,a,b,e=E.frame(fr[f],f,4,MU,CAP);emit(u,a,b);er.append(e);up.append(len(u))
    nt,sl=model();sm_=seam(nt,sl,ntB,slB,E)
    for u,a,b in sm_:emit(u,a,b)
    print(T.theme['name'],'N',T.N,'err %.2f%%'%(100*np.mean(er)),'uploads',np.mean(up),'seam steps',len(sm_),'banks',len(R_.b))
    R_.new();sb=len(R_.b)+1
    for k in range(0,T.N,256):
        d=b''.join(sd[k:k+256]);
        if k:R_.new()
        R_.b[-1]+=d
    R_.new() if R_.room()<7000 else None
    TR.append((T.N,len(sm_),*init,*st,sb));np.save(OUT+f'side{i}.npy',np.frombuffer(b''.join(sd),np.uint8).reshape(-1,64))
for k,(n,t) in enumerate((('tr_len','unsigned int'),('tr_seam','unsigned char'),('tr_ib','unsigned char'),('tr_ia','unsigned int'),('tr_sb','unsigned char'),('tr_sa','unsigned int'),('tr_db','unsigned char'))):ca(n,[t_[k] for t_ in TR],t)
ca('tr_pal',[v for T in Ts for v in T.theme['pal']])
# ---- sprites --------------------------------------------------------------
pb=[];pm=[]
for q in PLAYERS:
    d=b''
    for v in player_views(car(*q)):
        a,m=spr(v,5,2);d+=a;pm.append(m)
    pb.append(R_.put(d,True)[0])
ca('pl_bank',pb);ca('pl_mask',pm,'unsigned int')
rb=[];rm=np.zeros((10,29),int);so=[0]*10;cat=[(0,1,2),(3,4,5),(6,7,8,9)]
for q in RIVALS:
    M=car(*q)
    for grp in cat:
        d=b''
        for sz in grp:
            so[sz]=0x8000+len(d)
            for vi,v in enumerate(rival_views(M,sz)):
                a,m=spr(v,*SIZES[sz][1:]);d+=a;rm[sz,vi]|=m
        rb.append(R_.put(d)if len(d)<9000 and 0 else R_.put(d,True));rb[-1]=rb[-1][0]
ca('rv_bank',rb);ca('rv_mask',rm.ravel(),'unsigned int');ca('rv_ofs',so,'unsigned int');ca('rv_cat',[0,0,0,1,1,1,2,2,2,2])
ca('rv_cols',[s[1] for s in SIZES]);ca('rv_rows',[s[2] for s in SIZES]);ca('rv_view',[s[1]*s[2]*64 for s in SIZES],'unsigned int')
sc=[s[0] for s in SIZES];ca('rv_sizefor',[int(np.argmin([abs(np.log(max(m,.5)*2/49.)-np.log(s)) for s in sc])) for m in range(64)])
ca('offs',OFFS);ca('spr_pal',SPAL)
# effects: spark x2, smoke x2, boost flame (8x16, tiny 3D shards)
fx=b''
for k,(cols_,sz,n) in enumerate((((WH,YEL),1.1,3),((YEL,ORG),1.0,4),((LG,MG),1.5,4),((MG,DG),1.7,4),((CYA,WH),1.7,3))):
    rs=np.random.RandomState(11+k);m=Mesh()
    for j in range(n):
        q=rs.uniform(-1,1,3)*[1,2.6,1]*(.75 if k<4 else .2);a=rs.normal(size=(3,3));a/=np.linalg.norm(a,axis=1)[:,None];p=[q+w*sz*(1 if k<4 else np.array([1,3,1])) for w in a];m.tri(*p,cols_[j%2])
    fx+=spr(shot(m.arr(),8,16,4,8,2.4,0,0),1,2 if 0 else 1)[0]
fxl=R_.put(fx)
# ---- font / HUD -----------------------------------------------------------
chars=''.join(sorted(G));font=b''.join(planar(glyph(ch,WH,BLK)) for ch in chars)
mp=[0]*64
for i,ch in enumerate(chars):mp[ord(ch)-32]=i+1
blank=planar(np.full((8,8),BLK));font=blank+font
bars=b''
for col in(RED,CYA):
    for f in range(5):
        t=np.full((8,8),BLK);t[1:7,:]=DG;t[1:7,:f*2]=col;t[1,:f*2]=WH if f else DG;bars+=planar(t)
line=np.full((8,8),BLK);line[3]=DBLU;line[4]=BLU
hud=font+bars+planar(line);assert len(hud)//32<=86,len(hud)//32
ca('chr_map',mp);H_+=[f'#define T_BAR {1+len(chars)}',f'#define T_LINE {11+len(chars)}',f'#define HUD_TILES {len(hud)//32}']
hl=R_.put(hud)
# ---- pictures -------------------------------------------------------------
def picture(o,lim):
    c=cells(o);u,inv=np.unique(c,axis=0,return_inverse=True);inv=inv.ravel();cnt=np.bincount(inv).astype(float);alive=np.ones(len(u),bool)
    D=(u[:,None]!=u[None]).sum(2).astype(float);np.fill_diagonal(D,999)
    while alive.sum()>lim:
        Q=D+np.where(alive,0,9999)[None];Q=np.where(alive[:,None],Q,99999)*np.sqrt(cnt)[:,None];a,b=np.unravel_index(Q.argmin(),Q.shape)
        inv[inv==a]=b;cnt[b]+=cnt[a];alive[a]=False
    ids=np.unique(inv);re={k:i for i,k in enumerate(ids)}
    return b''.join(planar(u[k]) for k in ids),np.array([re[k] for k in inv],'<u2').tobytes(),len(ids)
o,pal=art.title(Ts[1]);t,m,n=picture(o,440);tl=R_.put(t+m,True);print('title tiles',n)
ca('ti_pal',pal);H_+=[f'#define TI_TILES {n}']
tt=[]
for q in PLAYERS:
    for v in art.turntable(q):tt.append(R_.put(tiles_of(np.where(v==0,BLK,v))))
ca('tt_bank',[x[0] for x in tt]);ca('tt_addr',[x[1] for x in tt],'unsigned int')
mm=[]
for T in Ts:t,m,n=picture(art.aerial(T),180);mm.append((*R_.put(t.ljust(180*32,b'\0')+m),n))
ca('mp_bank',[x[0] for x in mm]);ca('mp_addr',[x[1] for x in mm],'unsigned int')
for nm,l in(('FX',fxl),('HUD',hl),('TI',tl)):H_+=[f'#define {nm}_BANK {l[0]}',f'#define {nm}_ADDR {l[1]}']
# ---- music: original songs rendered to PSG register streams (tools/music.py) ----
import music
def _put(d):R_.b[-1]+=d
mus=music.pack(_put,lambda:R_.new() if R_.b[-1] else None,R_.room,lambda:(len(R_.b)+1,0x8000+len(R_.b[-1])))
for k,(nm,t_) in enumerate((('mu_bank','unsigned char'),('mu_addr','unsigned int'),('mu_lbank','unsigned char'),('mu_laddr','unsigned int'))):ca(nm,[r[k] for r in mus],t_)
open('../src/data.h','w').write('#ifndef DATA_H\n#define DATA_H\n'+'\n'.join(H_)+'\n#endif\n');open('../src/data.c','w').write(''.join(C_))
if not R_.b[-1]:R_.b.pop()
blob=b''.join(bytes(b).ljust(BANK,b'\0') for b in R_.b);assert all(len(b)<=BANK for b in R_.b);open(OUT+'bank_data.bin','wb').write(blob);print('data banks',len(R_.b),'of 254')
