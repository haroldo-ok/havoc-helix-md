/* flat polygon z-buffer rasteriser writing palette indices. ss x supersample + majority vote */
#include <math.h>
#include <string.h>
#include <stdlib.h>
static float *zb; static unsigned char *cb; static int capn=0;
static void tri(float*a,float*b,float*c,unsigned char col,int W,int H){
  float minx=fminf(a[0],fminf(b[0],c[0])),maxx=fmaxf(a[0],fmaxf(b[0],c[0]));
  float miny=fminf(a[1],fminf(b[1],c[1])),maxy=fmaxf(a[1],fmaxf(b[1],c[1]));
  int x0=minx<0?0:(int)minx,x1=maxx>=W?W-1:(int)maxx,y0=miny<0?0:(int)miny,y1=maxy>=H?H-1:(int)maxy;
  if(maxx<0||maxy<0||minx>=W||miny>=H)return;
  double ar=(double)(b[0]-a[0])*(c[1]-a[1])-(double)(b[1]-a[1])*(c[0]-a[0]);
  if(fabs(ar)<1e-9)return; double ia=1/ar;
  double w1dx=(c[1]-a[1])*ia,w1dy=-(c[0]-a[0])*ia,w2dx=-(b[1]-a[1])*ia,w2dy=(b[0]-a[0])*ia;
  for(int y=y0;y<=y1;y++){double py=y+.5-a[1];
    double w1=(x0+.5-a[0])*w1dx+py*w1dy,w2=(x0+.5-a[0])*w2dx+py*w2dy;
    float*z=zb+y*W+x0;unsigned char*o=cb+y*W+x0;
    for(int x=x0;x<=x1;x++,w1+=w1dx,w2+=w2dx,z++,o++){
      if(w1<0||w2<0||w1+w2>1)continue;
      float iz=a[2]+w1*(b[2]-a[2])+w2*(c[2]-a[2]);
      if(iz>*z){*z=iz;*o=col;}
    }}
}
/* cam: pos[3], right[3], up[3], fwd[3]; sky: nb bands thresholds(sin elev, descending) and colours; last colour=ground
   col 255 => transparent background if nb==0 */
void render(const float*T,const unsigned char*C,int n,const float*cam,float f,float cx,float cy,int W,int H,int ss,
            const float*sth,const unsigned char*scol,int nb,unsigned char*out,float*zout){
  int w=W*ss,h=H*ss; if(w*h>capn){capn=w*h;zb=realloc(zb,capn*4);cb=realloc(cb,capn);}
  memset(zb,0,w*h*4);
  const float*P=cam,*R=cam+3,*U=cam+6,*F=cam+9; float fs=f*ss,cxs=cx*ss,cys=cy*ss;
  if(nb==0)memset(cb,0,w*h);
  else for(int y=0;y<h;y++){float v=(cys-y-.5f)/fs;for(int x=0;x<w;x++){float u=(x+.5f-cxs)/fs;
    float dy=R[1]*u+U[1]*v+F[1];dy/=sqrtf(1+u*u+v*v);int k=0;while(k<nb-1&&dy<sth[k])k++;cb[y*w+x]=scol[k];}}
  const float N=0.6f;
  for(int i=0;i<n;i++,T+=9){float v[3][3];int in=0;
    for(int k=0;k<3;k++){float d[3]={T[k*3]-P[0],T[k*3+1]-P[1],T[k*3+2]-P[2]};
      v[k][0]=d[0]*R[0]+d[1]*R[1]+d[2]*R[2];v[k][1]=d[0]*U[0]+d[1]*U[1]+d[2]*U[2];v[k][2]=d[0]*F[0]+d[1]*F[1]+d[2]*F[2];
      if(v[k][2]>N)in++;}
    if(!in)continue;
    float q[4][3];int m=0;
    for(int k=0;k<3;k++){float*a=v[k],*b=v[(k+1)%3];
      if(a[2]>N){memcpy(q[m++],a,12);}
      if((a[2]>N)!=(b[2]>N)){float t=(N-a[2])/(b[2]-a[2]);q[m][0]=a[0]+t*(b[0]-a[0]);q[m][1]=a[1]+t*(b[1]-a[1]);q[m][2]=N;m++;}}
    for(int k=0;k<m;k++){float iz=1/q[k][2];q[k][0]=cxs+q[k][0]*fs*iz;q[k][1]=cys-q[k][1]*fs*iz;q[k][2]=iz;}
    for(int k=1;k+1<m;k++)tri(q[0],q[k],q[k+1],C[i],w,h);
  }
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int cnt[32]={0};int best=0,bc=-1;float z=0;
    for(int j=0;j<ss;j++)for(int i=0;i<ss;i++){int p=(y*ss+j)*w+x*ss+i;int c=cb[p]&31;cnt[c]++;if(zb[p]>z)z=zb[p];}
    for(int c=0;c<32;c++)if(cnt[c]>bc){bc=cnt[c];best=c;}
    out[y*W+x]=best;if(zout)zout[y*W+x]=z;}
}
