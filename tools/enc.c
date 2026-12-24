/* Stream encoder core: keeps an exact model of VRAM slots + name table. Uploads go only to slots not on screen, then cells flip in VBlank. */
#include <string.h>
#include <stdlib.h>
#define NC 576
#define NS 256
#ifndef FL
#define FL 1
#endif
#define CC 27
#define RC 100
typedef unsigned char u8;
static u8 slot[NS][64]; static int valid[NS],age[NS]; static int nt[NC]; /* slot | hf<<8 | vf<<9 */
static int NSL=NS; static u8 disp[NC][64];
static void flip(const u8*s,int f,u8*d){for(int y=0;y<8;y++)for(int x=0;x<8;x++)d[y*8+x]=s[(f&2?7-y:y)*8+(f&1?7-x:x)];}
static int diff(const u8*a,const u8*b,int lim){int n=0;for(int r=0;r<64;r+=16){for(int i=0;i<16;i++)n+=a[r+i]!=b[r+i];if(n>lim)return n;}return n;}
void enc_init(int nslots){NSL=nslots;for(int i=0;i<NS;i++){valid[i]=i<16;age[i]=-1;memset(slot[i],i&15,64);}for(int c=0;c<NC;c++){nt[c]=0;memset(disp[c],0,64);}}
void enc_get(int*o,u8*s){memcpy(o,nt,sizeof nt);memcpy(s,slot,sizeof slot);}
void enc_keep_only_shown(void){int u[NS]={0};for(int c=0;c<NC;c++)u[nt[c]&255]=1;for(int i=16;i<NS;i++)if(!u[i])valid[i]=0;}
/* returns number of uploads; up_slot[], up_pix[][64]; ntout = new table; costcap in cycles for name-table burst */
int enc_frame(const u8*tgt,int fno,int th,int maxup,int costcap,int*up_slot,u8*up_pix,int*ntout,int*errout){
  static int cerr[NC],want[NC],best[NC],berr[NC];int newnt[NC];memcpy(newnt,nt,sizeof nt);
  int need[NC],nn=0;
  for(int c=0;c<NC;c++){const u8*t=tgt+c*64;cerr[c]=diff(disp[c],t,64);if(!cerr[c])continue;
    {int k=0,h[16]={0},b=0;for(int q=0;q<64;q++)h[t[q]&15]++;for(int q=1;q<16;q++)if(h[q]>h[b])b=q;if(h[b]>=59)k=64; /* flat cells always snap to the resident solid tile: no stray specks, no upload */
     if(k==64){if(nt[c]!=b){newnt[c]=b;cerr[c]=cerr[c]*3+8;}continue;}}
    if(cerr[c]<=th)continue;
    int be=99,b=0;u8 f[4][64];for(int k=0;k<4;k++)flip(t,k,f[k]);
    for(int s=0;s<NSL&&be>0;s++)if(valid[s])for(int k=0;k<(s<16?1:FL);k++){int e=diff(slot[s],f[k],be);if(e<be){be=e;b=s|k<<8;}}
    best[c]=b;berr[c]=be;
    if(be<=th){newnt[c]=b;}else need[nn++]=c;}
  /* group identical needs */
  int nu=0;int grp[NC],gc[NC],gw[NC],ng=0;static u8 gp[NC][64];int gf[NC];
  for(int i=0;i<nn;i++){int c=need[i];u8 f[4][64];for(int k=0;k<4;k++)flip(tgt+c*64,k,f[k]);int g,k=0;
    for(g=0;g<ng;g++){for(k=0;k<FL;k++)if(diff(gp[g],f[k],th/2)<=th/2)break;if(k<FL)break;}
    if(g==ng){memcpy(gp[g],tgt+c*64,64);gc[g]=0;gw[g]=0;ng++;k=0;}
    grp[i]=g;gf[i]=k;int e=cerr[c]<berr[c]?cerr[c]:berr[c];gw[g]+=e;gc[g]++;}
  int ord[NC];for(int g=0;g<ng;g++)ord[g]=g;
  for(int i=1;i<ng;i++){int o=ord[i],j=i;while(j&&gw[ord[j-1]]<gw[o]){ord[j]=ord[j-1];j--;}ord[j]=o;}
  int gs[NC];memset(gs,-1,sizeof gs);
  /* non-uploaded cells fall back to best approximations first, so slots they use are pinned */
  int ref[NS]={0};for(int c=0;c<NC;c++)ref[nt[c]&255]=1;
  for(int i=0;i<nn;i++){int c=need[i];int r;for(r=0;r<ng;r++)if(ord[r]==grp[i])break;
     if(r>=maxup&&berr[c]<cerr[c])newnt[c]=best[c];}
  for(int c=0;c<NC;c++)ref[newnt[c]&255]=1;
  for(int r=0;r<ng&&r<maxup;r++){int g=ord[r];int s=-1;for(int q=16;q<NSL;q++)if(!ref[q]&&(s<0||(!valid[q]&&valid[s])||(valid[q]==valid[s]&&age[q]<age[s])))s=q;
    if(s<0)break;ref[s]=1;gs[g]=s;memcpy(slot[s],gp[g],64);valid[s]=1;up_slot[nu]=s;memcpy(up_pix+nu*64,gp[g],64);nu++;}
  for(int i=0;i<nn;i++){int c=need[i];if(gs[grp[i]]>=0)newnt[c]=gs[grp[i]]|gf[i]<<8;else if(berr[c]<cerr[c]&&newnt[c]==nt[c]&&valid[best[c]&255]){int ok=1;for(int q=0;q<nu;q++)if(up_slot[q]==(best[c]&255))ok=0;if(ok)newnt[c]=best[c];}}
  /* name-table burst cost: merge single-cell gaps handled by emitter; drop lowest-value cells while over cap */
  for(;;){int cost=0,p=-99;for(int c=0;c<NC;c++)if(newnt[c]!=nt[c]){int sr=p>=0&&p/32==c/32;cost+=sr&&c-p<=3?CC*(c-p):CC+RC;p=c;}
    if(cost<=costcap)break;int w=-1,wv=1<<30;for(int c=0;c<NC;c++)if(newnt[c]!=nt[c]){u8 d[64];flip(slot[newnt[c]&255],newnt[c]>>8,d);int gain=cerr[c]-diff(d,tgt+c*64,64);
        int iso=!((c&&newnt[c-1]!=nt[c-1])||(c<NC-1&&newnt[c+1]!=nt[c+1]));gain=gain*2/(iso?3:1);if(gain<wv){wv=gain;w=c;}}
    if(w<0)break;newnt[w]=nt[w];}
  int err=0;memcpy(nt,newnt,sizeof nt);for(int c=0;c<NC;c++){flip(slot[nt[c]&255],nt[c]>>8,disp[c]);err+=diff(disp[c],tgt+c*64,64);age[nt[c]&255]=fno;}
  memcpy(ntout,nt,sizeof nt);*errout=err;return nu;}
