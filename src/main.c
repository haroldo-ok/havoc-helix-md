/* HAVOC HELIX - an original stunt racer for the Sega Master System */
#include "SMSlib.h"
#include "game.h"
#include "data.h"
SMS_EMBED_SEGA_ROM_HEADER(9999,0);
SMS_EMBED_SDSC_HEADER_AUTO_DATE(1,0,"Havoc Helix team","HAVOC HELIX","Original stunt racer with pre-rendered polygon circuits");
#define HT 170            /* first HUD tile */
#define LAPS 3
#define NR 5
#define HUDATTR (TILE_USE_SPRITE_PALETTE|TILE_PRIORITY)
#define WIN ((const u8*)0x8000)
__sfr __at 0x7E VCNT;
/* ---- state (globals so the test harness can name them) ---- */
u8 game_state,trk,carsel,cup,cup_round;             /* 0 title 1 car 2 circuit 3 race 4 results */
u16 N; u16 showc; u16 sp; u16 rec_i; u16 rec_end;
u16 ppos,pfr,pvel; s16 plane_,plv; u8 pst,ptm,pdmg,pvolt,plap,pinv,finished,frank; u8 pfall; u8 paused;
u16 vmaxseen,slip,flips;
u16 rpos[NR],rfr[NR],rvel[NR]; s16 rlane[NR]; s8 rtgt[NR]; u8 rdmg[NR],rst[NR],rtm[NR],rcd[NR]; s8 rcurve[NR]; u8 rfl[NR];
u8 pts[NR+1]; u8 order[NR+1];
u8 rai,acc; u8 meta_fl; s8 meta_cv; u8 rank; u8 cd; u8 cdt;
u8 tmin,tsec,tten,tfr; u16 rnd; u8 fc; u16 keys;
static u16 kprev; u8 score_w; u8 demo; u16 demot;
static const char *msg; static u8 msgt;
/* player car stats: grip, accel, top (>>7), armour divider */
static const u16 st_grip[3]={34,26,30}; static const u8 st_acc[3]={95,80,115}; static const u16 st_top[3]={26200,25200,26900}; static const u8 st_arm[3]={5,3,7};
static const char*const car_nm[3]={"MANTIS","ANVIL ","COMET "}; static const char*const trk_nm[4]={" RUST CANYON "," NEON  DOCKS ","GLACIER WORKS","  HAVOC CUP  "};
static const char*const rv_nm[6]={"EMBER","WASP ","TUSK ","VEX  ","GLINT","YOU  "}; static const u8 ptab[6]={10,6,4,3,2,1};
static const u8 bars[3][3]={{6,4,4},{3,3,6},{5,6,2}};

static u8 rand8(void){rnd=(rnd>>1)^((rnd&1)?0xB400:0);return (u8)rnd;}
/* ---- text ---- */
static u8 want[3][32],have[3][32]; static u8 hrow,dirty[3]; static const u8 hy[3]={1,2,22};
static void txt(u8 r,u8 x,const char*s){dirty[r]=1;u8*d=&want[r][x];while(*s)*d++=chr_map[(u8)*s++-32];}
static void dig(u8 r,u8 x,u8 v){u8*d=&want[r][x];v=chr_map[v+16];if(*d!=v){*d=v;dirty[r]=1;}}
static void num3(u8 r,u8 x,u8 v){u8 a=0,b=0;while(v>=100){v-=100;a++;}while(v>=10){v-=10;b++;}dig(r,x,a);dig(r,x+1,b);dig(r,x+2,v);}
static void clr(u8 r){u8 i;dirty[r]=1;for(i=0;i<32;i++)want[r][i]=0;}
static void hud_flush(void){
  u8 i,n=0;u8*w,*h; if(++hrow>2)hrow=0; if(!dirty[hrow])return; w=want[hrow];h=have[hrow];
  for(i=0;i<32;i++,w++,h++)if(*w!=*h){*h=*w;SMS_setTileatXY(i,hy[hrow],(HT+*w)|HUDATTR);if(++n==8)return;}
  dirty[hrow]=0;
}
static void bar(u8 x,u8 v,u8 col){u8 i;u8*d=&want[2][x];for(i=0;i<6;i++){u8 f=v>15?4:v>>2;f+=T_BAR+col;if(*d!=f){*d=f;dirty[2]=1;}d++;v=v>16?v-16:0;}}
static void say(const char*s,u8 t){clr(1);txt(1,8,s);msg=s;msgt=t;}
static void print(u8 x,u8 y,const char*s){SMS_setNextTileatXY(x,y);while(*s)SMS_setTile((HT+chr_map[(u8)*s++-32])|HUDATTR);}
static void vsync(void){SMS_waitForVBlank();vb=0;fc++;rand8();keys=SMS_getKeysStatus();}
static void load(u8 b,u16 a,u16 t,u16 n){SMS_mapROMBank(b);SMS_loadTiles((const void*)a,t,n);}
static void cls(void){u16 i;SMS_setNextTileatXY(0,0);for(i=0;i<768;i++)SMS_setTile(HT|HUDATTR);}
static void nosprites(void){SMS_initSprites();SMS_copySpritestoSAT();}
/* ---- car sprites: two VRAM buffers per car, pictures streamed from ROM ---- */
static u16 ckey[4]; static u8 cbuf[4],ccols[4],crows[4]; static u16 cmask[4]; u8 rslot[3]; /* rival shown by draw slot 1..3 */
static u8 qx,qy,qt,qc; static u16 qm;
static void emit_row(void) __naked{         /* one row of 8x16 sprites straight into SMSlib's table */
__asm
  ld a,(_SpriteNextFree)
  ld e,a
  ld d,#0
  ld hl,#_SpriteTableXN
  add hl,de
  add hl,de
  push hl
  ld hl,#_SpriteTableY
  add hl,de
  ex de,hl
  pop hl
  ld a,(_qc)
  ld b,a
  ld a,(_qy)
  ld c,a
1$:
  push hl
  ld hl,#_qm+1
  srl (hl)
  dec hl
  rr (hl)
  pop hl
  jr nc,2$
  ld a,(_SpriteNextFree)
  cp a,#63
  jr nc,2$
  inc a
  ld (_SpriteNextFree),a
  ld a,c
  ld (de),a
  inc de
  ld a,(_qx)
  ld (hl),a
  inc hl
  ld a,(_qt)
  ld (hl),a
  inc hl
2$:
  ld a,(_qx)
  add a,#8
  ld (_qx),a
  ld a,(_qt)
  add a,#2
  ld (_qt),a
  djnz 1$
  ret
__endasm;
}
static void put(u8 s,s16 x,s16 y){           /* bottom-centre at x,y */
  static u8 r,n,xl,yl; u8 a;
  a=(u8)(y>>8); if(a)return; yl=(u8)y;
  n=ccols[s];r=crows[s];qm=cmask[s];qt=(s<<5)+(s<<3);if(cbuf[s])qt+=20;
  a=r==2?28:14; if(yl<a+1)return; yl-=a; if(yl>188)return;
  x-=n<<2; a=(u8)(x>>8); xl=(u8)x;
  if(a==0&&xl<=(u8)(255-(n<<3))){
    qx=xl;qc=n;qy=yl-1;emit_row(); if(r==2&&yl<173){qx=xl;qy=yl+15;emit_row();}
    return;}
  if(a!=0&&a!=255)return; if(a==255&&xl<216)return;
  while(1){ u8 k;s16 xx=x;qy=yl-1;for(k=n;k;k--,xx+=8){if(xx>=0&&xx<249){qx=(u8)xx;qc=1;emit_row();}else{qt+=2;qm>>=1;}} if(--r==0||yl>172)return; yl+=16;}
}
static u8 um5(u8 a,u8 b) __naked{            /* (a*b)>>5, a<=127, b<64, unsigned */
  (void)a;(void)b;
__asm
  ld e,a
  ld d,#0
  ld h,l
  sla h
  sla h
  ld l,d
  add hl,hl
  jr nc,1$
  add hl,de
1$:
  add hl,hl
  jr nc,2$
  add hl,de
2$:
  add hl,hl
  jr nc,3$
  add hl,de
3$:
  add hl,hl
  jr nc,4$
  add hl,de
4$:
  add hl,hl
  jr nc,5$
  add hl,de
5$:
  add hl,hl
  jr nc,6$
  add hl,de
6$:
  add hl,hl
  add hl,hl
  add hl,hl
  ld a,h
  ret
__endasm;
}
static void upl(u8 s,u8 bank,u16 a,u8 cols,u8 rows,u16 mask,u16 key){
  u8 nb=!cbuf[s];SMS_mapROMBank(bank);SMS_loadTiles((const void*)a,s*40+(nb?20:0),((u16)cols*rows)<<6);
  cbuf[s]=nb;ccols[s]=cols;crows[s]=rows;cmask[s]=mask;ckey[s]=key;}
static u8 pframe; 
static void pl_frame(void){if(ckey[0]!=pframe){u16 a=0x8000;u8 f=pframe;while(f--)a+=640;upl(0,pl_bank[carsel],a,5,2,pl_mask[carsel*17+pframe],pframe);}}

/* ---- projection through the baked world table ---- */
static u8 near_[12*5+4];                      /* table row for the shown position, in RAM */
static void copy64(const u8*s) __naked{(void)s;
__asm
  ld de,#_near_
  ld bc,#64
  ldir
  ret
__endasm;
}
static void fetch(void){u16 p=sp;const u8*s;SMS_mapROMBank(tr_db[trk]+(u8)(p>>8));s=WIN+((p&255)<<6);copy64(s);}
static s16 px_,py_; static u8 psz,pvw;
static s8 lp(s8 a,s8 b,u8 t){s8 d=(b>>1)-(a>>1);return d<0?a-(s8)(um5(-d,t)<<1):a+(s8)(um5(d,t)<<1);}
static u8 lpu(u8 a,u8 b,u8 t){return b>=a?a+(um5((u8)(b-a)>>1,t)<<1):a-(um5((u8)(a-b)>>1,t)<<1);}
static void lateral(s8 l,s8 rx,s8 ry){          /* move px_,py_ sideways across the road */
  u8 al=l<0?-l:l,neg=l<0,q;
  if(rx<0){q=um5(-rx,al);if(neg)px_+=q;else px_-=q;}else{q=um5(rx,al);if(neg)px_-=q;else px_+=q;}
  if(ry<0){q=um5(-ry,al);if(neg)py_+=q;else py_-=q;}else if(ry){q=um5(ry,al);if(neg)py_-=q;else py_+=q;}
}
static const u8 kof[34]={0,1,2,3,4,4,5,5,6,6,6,7,7,7,7,8,8,8,8,8,9,9,9,9,9,9,10,10,10,10,10,10,10,10};
static const u8 rspan[11]={0,0,0,0,0,0,21,16,13,10,8};
static const u8 span[11]={1,1,1,1,2,2,3,4,5,6,8};
static u8 project(s16 d,s8 lane){              /* d: 8.8 positions ahead */
  static u8 k,t;static s8 rx,ry;const u8*e;u8 m;static u8 w;
  if(d<0){ if(near_[4]==255||near_[9]==255)return 0; /* extrapolate toward the camera */
    t=(u8)((-d)>>3); if(t>40)return 0; e=near_;
    px_=(s16)(e[0]<<1)-lpu(e[0],e[5],t);py_=(s16)(e[1]<<1)-lpu(e[1],e[6],t);rx=e[2];ry=e[3];rx+=rx>>2;pvw=e[4];
  }else{ w=(u8)(d>>8);
    if(w>=34)return 0; k=kof[w]; e=near_+(u8)(k*5); if(e[4]==255||e[9]==255)return 0;
    t=span[k]; m=(u8)d; if(t==1)t=m>>3;
    else{ m>>=4; m|=(u8)(w-offs[k])<<4; t=t==2?m:um5(m,rspan[k]); }
    px_=lpu(e[0],e[5],t);py_=lpu(e[1],e[6],t);rx=lp((s8)e[2],(s8)e[7],t);ry=lp((s8)e[3],(s8)e[8],t);pvw=t>15?e[9]:e[4];
  }
  lateral(lane,rx,ry);
  if(rx<0)rx=-rx;if(ry<0)ry=-ry; m=(u8)rx>(u8)ry?(u8)rx+((u8)ry>>1):(u8)ry+((u8)rx>>1); m>>=1; psz=rv_sizefor[m>63?63:m];
  return 1;
}
/* ---- circuit stream control ---- */
static void stream_start(void){
  u16 i;const u8*s;u16 a=tr_ia[trk];
  N=tr_len[trk];SMS_mapROMBank(tr_ib[trk]);SMS_loadTiles((const void*)a,256,6144);
  s=(const u8*)(a+6144);SMS_setNextTileatXY(0,3);for(i=0;i<576;i++)SMS_setTile(256|*s++);
  st_bank=tr_sb[trk];st_ptr=tr_sa[trk];st_ready=0;showc=0;sp=0;rec_i=1;rec_end=N+tr_seam[trk];fetch();
}
static void flip_done(void){
  flips++;
  if(rec_i<=N){showc++;sp=rec_i==N?0:rec_i;}
  if(++rec_i==rec_end){rec_i=1;st_bank=tr_sb[trk];st_ptr=tr_sa[trk];}
}
/* ---- race ---- */
static void race_init(void){
  u8 i;ppos=0;pfr=0;pvel=0;plane_=28<<8;plv=0;pst=0;ptm=0;pdmg=0;pvolt=30;plap=0;pinv=0;finished=0;frank=0;paused=0;tmin=tsec=tten=tfr=0;cd=4;cdt=25;rank=6;eng_vol=0;slip=0;flips=0;vmaxseen=0;score_w=0;
  for(i=0;i<NR;i++){rpos[i]=3+(i<<1);rfr[i]=0;rvel[i]=0;rlane[i]=(i&1)?28<<8:-(28<<8);rtgt[i]=(i&1)?28:-28;rdmg[i]=rst[i]=rtm[i]=rcd[i]=0;rcurve[i]=0;rfl[i]=0;}
  for(i=0;i<4;i++)ckey[i]=0xFFFF;rslot[0]=rslot[1]=rslot[2]=255;pframe=2;
}
static void hurt(u8 d){u8 q=d-(u8)(((u16)d*st_arm[carsel])>>4);if(!q)q=1;/* armour: lower st_arm = tougher */
  if(carsel==1&&q>2)q-=q>>1; pdmg+=q;
  if(pdmg>=100&&pst==0){pdmg=100;pst=2;ptm=65;pvel=0;snd_noise(4,60);say("WRECKED! REBUILDING",15);}}
static void crash(const char*m){pst=1;ptm=40;pfall=0;snd_noise(5,50);say(m,10);}
static s16 rdl[NR];
static void rival_ai(u8 i){                   /* one car per step */
  u16 v,t;s16 l;s16 d;u8 a; u16 p=rpos[i];const u8*s;
  if(rst[i])return;
  while(p>=N)p-=N;SMS_mapROMBank(tr_db[trk]+(u8)(p>>8));s=WIN+((p&255)<<6)+60;rcurve[i]=(s8)s[0];
  if((rand8()&15)==0)rtgt[i]=(s8)((u8)rnd&63)-32+((i&1)?6:-6);
  t=25300+trk*300-(i<<8); d=(s16)(rpos[i]-ppos);
  if(d>50)t-=3600;else if(d>18)t-=1300;else if(d<-24)t+=5600;else if(d<-5)t+=3400;else t+=(u16)(rtgt[i]&31)<<6;
  a=rcurve[i]<0?-rcurve[i]:rcurve[i]; if(a>30)t-=(u16)a<<4;
  if(finished&&d>-60)t=16000;
  v=rvel[i]; if(v+780<t)v+=780;else if(v>t+600)v-=600;else v=t; rvel[i]=v;
  l=rlane[i]>>8; if(d>0&&d<6&&(i&1))l-=(plane_>>8);else l-=rtgt[i];
  rdl[i]=l>2?-170:l<-2?170:0;
}
static void rivals_move(void){
  u8 i;u16*p=rpos,*f=rfr,*v=rvel;s16*l=rlane;
  for(i=0;i<NR;i++,p++,f++,v++,l++){
    if(rcd[i])rcd[i]--;
    if(rst[i]){if(!--rtm[i]){rst[i]=0;rdmg[i]=0;*v=16000;}continue;}
    {u16 a=*v<<1,t=*f+a;*f=t;if(t<a)++*p;}
    if(rdl[i]){s16 q=*l+rdl[i];if(q>12800)q=12800;if(q<-12800)q=-12800;*l=q;}
  }
}
static void clash(u8 i){
  s16 d;s16 q;s16 dl;u8 al;
  d=(s16)(rpos[i]-ppos); if(d>1||d<-2)return; if(rst[i]||rcd[i]||pst||pinv)return;
  q=(d<<8)+(s16)(rfr[i]>>8)-(s16)(pfr>>8); if(q>320||q<-320)return;
  dl=(rlane[i]-plane_)>>8; al=dl<0?-dl:dl; if(al>=19)return;
  rcd[i]=9; snd_noise(4,14); score_w++;
  if((q>150||q<-150)&&al<14){           /* nose to tail */
    if(q>0){u16 rel=pvel>rvel[i]?pvel-rvel[i]:0;rdmg[i]+=1+(u8)(rel>>11);rvel[i]=pvel+1500;pvel=pvel>5000?pvel-(pvel>>2):pvel;hurt(4);}
    else{rvel[i]-=rvel[i]>>2;pvel+=1200;hurt(5);}
  }else{                                 /* door to door */
    s16 k=dl>0?700:-700; plv-=k;rlane[i]+=dl>0?2300:-2300;rtgt[i]=(s8)(rlane[i]>>8);hurt(3);rdmg[i]+=(carsel==1)?2:1;
  }
  pvolt+=6;if(pvolt>100)pvolt=100;
  if(rdmg[i]>=7){rst[i]=1;rtm[i]=75;rvel[i]=0;snd_noise(5,44);pvolt+=25;if(pvolt>100)pvolt=100;say("RIVAL SCRAPPED!",11);}
}
static void tick(void){
  u8 i;u16 t,top;s16 push;
  if(cd){ if(!--cdt){cd--;cdt=25; if(cd){snd_tone(420,0,10);say(cd==3?"       3":cd==2?"       2":"       1",8);}else{snd_tone(210,0,24);say("      GO!",8);}} 
    if(cd)return;}
  if(!finished&&++tfr==3){tfr=0;if(++tten==10){tten=0;if(++tsec==60){tsec=0;tmin++;}}}
  if(++rai==NR)rai=0; rival_ai(rai); rivals_move();
  /* road under the player */
  meta_cv=(s8)near_[60];meta_fl=near_[61];
  if(pinv)pinv--;
  if(pst==0){
    u8 air=meta_fl&4;
    top=st_top[carsel]-((u16)pdmg<<5);
    if(finished||demo){                     /* autopilot: attract mode and the cool-down lap */
      s8 l=(s8)(plane_>>8);
      keys=PORT_A_KEY_1;l-=meta_cv>>2;l+=plv>>5;
      if(l>7)keys|=PORT_A_KEY_LEFT;else if(l<-7)keys|=PORT_A_KEY_RIGHT;
      if(!finished&&pvolt>60&&meta_cv<12&&meta_cv>-12)keys|=PORT_A_KEY_2;
      if((plane_>40<<8&&meta_cv<-20)||(plane_<-(40<<8)&&meta_cv>20))keys&=~PORT_A_KEY_1;
      if(finished)top=17000;
    }
    if(!air){
      if((keys&PORT_A_KEY_2)&&pvolt){ top+=5200; if(fc&1)pvolt--; if(pvel<top)pvel+=520; }
      if(keys&(PORT_A_KEY_1|PORT_A_KEY_2)){ if(pvel<top)pvel+=(u16)st_acc[carsel]<<1;else pvel-=pvel>>6; }
      else pvel-=pvel>>6;
      if(keys&PORT_A_KEY_DOWN)pvel-=pvel>>4;
      if(pvel>31400)pvel=31400;
      if(keys&PORT_A_KEY_LEFT){plv-=st_grip[carsel]<<1;if(plv>0)plv-=plv>>2;}
      else if(keys&PORT_A_KEY_RIGHT){plv+=st_grip[carsel]<<1;if(plv<0)plv+=(-plv)>>2;}
      else plv-=plv>>2;
      if(plv>420)plv=420;if(plv<-420)plv=-420;
      if(pvel>1500){ i=(u8)(pvel>>8);
        plane_+=pvel>14000?plv<<1:plv;
        push=(s16)meta_cv*i; plane_-=(push>>4)+(push>>5); }
    }
    if(pvel>vmaxseen)vmaxseen=pvel;
    if(plane_>57<<8||plane_<-(57<<8)){
      if((meta_fl&1)&&!pinv&&!finished){crash("OVER THE EDGE");pfall=1;}
      else{ plane_=plane_>0?57<<8:-(57<<8); plv=plane_>0?-90:90; pvel-=pvel>>5; if((fc&3)==0){hurt(2);snd_noise(4,8);} }
    }
    if((meta_fl&2)&&(fc&3)==0&&pvolt<100){pvolt++; if(plane_<5120&&plane_>-5120&&pvolt<100)pvolt++;}
    if(air&&pvel<16500&&!pinv&&!finished){crash("TOO SLOW TO JUMP");pfall=1;}
  }else{
    if(ptm)ptm--;
    if(pst<3&&!ptm){ if(pst==2)pdmg=0;else hurt(12); if(pst!=2||!pdmg){pst=3;ptm=35;plane_=0;plv=0;pvel=13500;} }
    else if(pst==3){ pvel=13500; if(!ptm&&!(meta_fl&4)){pst=0;pinv=30;} }
    else pvel=0;
  }
  t=pfr+(pvel<<1); if(t<(pvel<<1)){ppos++;
    if(ppos==N||ppos==(N<<1)||ppos==N*3){plap++;pdmg=pdmg>20?pdmg-20:0;
      if(plap==LAPS){finished=1;frank=rank;ptm=120;snd_music(1);eng_vol=0;say(rank==1?"  YOU WIN THE RACE!":"    FINISHED!",40);}
      else{snd_tone(250,-3,20);say(plap==LAPS-1?"    FINAL LAP":"      LAP 2",11);}}}
  pfr=t;
  for(i=0;i<NR;i++)clash(i);
}
static void hud(void){
  switch(fc&7){
  case 0:{u8 i,r=1;for(i=0;i<NR;i++)if(rpos[i]>ppos||(rpos[i]==ppos&&rfr[i]>pfr))r++;if(!finished)rank=r;dig(0,5,finished?frank:r);break;}
  case 1:dig(0,14,plap>=LAPS?LAPS:plap+1);dig(0,24,tmin);break;
  case 2:{u8 s=tsec,a=0;while(s>=10){s-=10;a++;}dig(0,26,a);dig(0,27,s);dig(0,29,tten);break;}
  case 3:bar(5,100-pdmg,0);break;
  case 4:bar(17,pvolt,5);break;
  case 5:num3(2,25,(u8)(pvel>>7));break;
  }
  if(msgt&&(fc&7)==6&&!--msgt)clr(1);
}
static u8 fxseq;
static void draw(void){
  static u8 i,k,best;s16 d;static s16 dd[NR];static u8 vis[NR];static s8 ln;u16 key;static u8 view,done,s;static s16 sx[4],sy[4];static u8 ok[4];s16 y;
  static u8 pick[3]; static u8 pf; done=0; pf=(u8)(pfr>>8);
  SMS_initSprites();
  /* the three nearest rivals in view */
  for(i=0;i<NR;i++){d=(s16)(rpos[i]-ppos);if(d<-1||d>33){vis[i]=0;continue;}{u8 z=(u8)(rfr[i]>>8);d=((u16)(u8)d<<8)+z;d-=pf;}dd[i]=d;vis[i]=d>-330;}
  pick[0]=pick[1]=pick[2]=255;
  for(i=0;i<NR;i++){if(!vis[i])continue;d=dd[i];
    if(pick[0]==255||d<dd[pick[0]]){pick[2]=pick[1];pick[1]=pick[0];pick[0]=i;}
    else if(pick[1]==255||d<dd[pick[1]]){pick[2]=pick[1];pick[1]=i;}
    else if(pick[2]==255||d<dd[pick[2]])pick[2]=i;}
  for(k=0;k<3;k++)if(pick[k]!=255)vis[pick[k]]=2;
  /* keep slot ownership stable */
  for(s=0;s<3;s++){k=rslot[s];if(k!=255&&vis[k]!=2){rslot[s]=255;ckey[s+1]=0xFFFF;}else if(k!=255)vis[k]=3;}
  for(k=0;k<3;k++){i=pick[k];if(i!=255&&vis[i]==2)for(s=0;s<3;s++)if(rslot[s]==255){rslot[s]=i;ckey[s+1]=0xFFFF;vis[i]=3;break;}}
  /* player picture */
  ok[0]=1; {s8 l=(s8)(plane_>>8);if(near_[4]==255){px_=128;py_=136;lateral(l,48,0);}else{px_=near_[0];py_=near_[1];lateral(l,(s8)near_[2],(s8)near_[3]);}} sx[0]=px_;sy[0]=py_;
  if(pst==0||pst==3){ i=plv>150?4:plv>50?3:plv<-150?0:plv<-50?1:2; if(meta_fl&4)sy[0]-=3; else if(pvel>9000&&(fc&4))sy[0]--; pframe=i; if((pst==3||pinv)&&(fc&2))ok[0]=0; }
  else{ i=((pst==2?65:40)-ptm)<<1;
    if(pfall&&i<26){pframe=5+((i>>2)&7);sy[0]+=(s16)i*2;}
    else if(pst==1&&!pfall&&i<24)pframe=5+((i>>2)&7);
    else{ i=(i-(pst==2?0:24))>>3; if(i<4)pframe=13+i;else ok[0]=0; } }
  if(ckey[0]!=pframe&&ok[0]){pl_frame();done=1;}
  /* rivals */
  for(s=1;s<4;s++){ok[s]=0;i=rslot[s-1];if(i==255)continue;ln=(s8)(rlane[i]>>8);if(!project(dd[i],ln))continue;
    ok[s]=1;sx[s]=px_;sy[s]=py_;
    if(rst[i]){k=(75-rtm[i])>>2;if(k>3){ok[s]=0;continue;}view=psz<3?5+k:25+k;}
    else {view=pvw;if(psz<3)while(view>=5)view-=5;}
    key=((u16)psz<<8)|view;
    if(key!=ckey[s]&&!done&&(((fc&1)&&(ckey[s]>>8!=psz||(fc&2)))||ckey[s]==0xFFFF)){u16 a=rv_ofs[psz];u8 n=view;while(n--)a+=rv_view[psz];
      upl(s,rv_bank[i*3+rv_cat[psz]],a,rv_cols[psz],rv_rows[psz],rv_mask[(u16)psz*29+view],key);done=1;}
    if(ckey[s]==0xFFFF)ok[s]=0;
  }
  /* effects in front of everything, then cars from near to far */
  if(ok[0]&&(pst==0)){y=sy[0]-14;
    if((plane_>=57<<8||plane_<=-(57<<8))&&(fc&2))SMS_addSprite((u8)(sx[0]+(plane_>0?12:-20)),(u8)y,(fc&4)?160:162);
    else if((keys&PORT_A_KEY_2)&&pvolt&&(fc&1)&&!finished&&!cd)SMS_addSprite((u8)(sx[0]-4),(u8)(y+6),168);
    else if(pdmg>60&&(fc&4))SMS_addSprite((u8)(sx[0]-4),(u8)(y-10-(fc&3)),(fc&8)?164:166);}
  k=0;
  for(best=0;best<3;best++){i=pick[best];if(i==255)break;if(!k&&dd[i]>=0){if(ok[0])put(0,sx[0],sy[0]);k=1;}
    for(s=1;s<4;s++)if(rslot[s-1]==i&&ok[s])put(s,sx[s],sy[s]);}
  if(!k&&ok[0])put(0,sx[0],sy[0]);
}
static void race(void){
  u8 i,n,go;
  SMS_displayOff();nosprites();cls();SMS_setSpriteMode(SPRITEMODE_TALL);SMS_useFirstHalfTilesforSprites(1);
  load(FX_BANK,FX_ADDR,160,320);SMS_loadBGPalette(tr_pal+((u16)trk<<4));
  race_init();stream_start();
  for(i=0;i<3;i++){clr(i);for(n=0;n<32;n++)have[i][n]=0;}
  SMS_setNextTileatXY(0,21);for(i=0;i<32;i++)SMS_setTile((HT+T_LINE)|HUDATTR);
  txt(0,1,"POS  /6  LAP  /3  TIME  :  .");txt(2,1,"HULL");txt(2,12," VOLT");txt(2,28,"KMH");
  for(i=0;i<9;i++)hud_flush();
  snd_music(2+trk);vsync();SMS_displayOn();go=0;vb=0;acc=0;
  for(;;){
    while(vb<2); if(vb>2||VCNT<192||VCNT>202){slip++;SMS_waitForVBlank();}
    n=vb;vb=0; if(n>4)n=4; acc+=n;
    UNSAFE_SMS_copySpritestoSAT(); if(go){stream_flip();flip_done();go=0;fetch();}
    fc++;keys=SMS_getKeysStatus();
    if(demo&&demot){if((keys&(PORT_A_KEY_1|PORT_A_KEY_2))||!--demot)break;}
    if(SMS_queryPauseRequested()){SMS_resetPauseRequest();paused=!paused;if(paused){eng_vol=0;say(eng_on?"PAUSED   UP: ENGINE ON ":"PAUSED   UP: ENGINE OFF",255);}else clr(1);}
    if(paused){ /* Up swaps the third music voice for an engine note */
      if((keys&~kprev)&PORT_A_KEY_UP){eng_on=!eng_on;say(eng_on?"PAUSED   UP: ENGINE ON ":"PAUSED   UP: ENGINE OFF",255);}
      kprev=keys;hud_flush();msgt=255;if((keys&(PORT_A_KEY_1|PORT_A_KEY_2))==(PORT_A_KEY_1|PORT_A_KEY_2)){paused=0;break;}continue;}
    while(acc>1){acc-=2;if((s16)(ppos-showc)>=2)break;tick();}
    if(!finished&&!cd){eng_vol=pst==0||pst==3?6:0;eng_per=760-(pvel>>6);} 
    hud();if(demo&&demot&&!msgt&&!cd)say("      DEMO",40);hud_flush();
    if(finished&&!--ptm)break;
    stream_up();
    go=st_ready&&(rec_i>N||ppos>showc);
    draw();
  }
  eng_vol=0;SMS_displayOff();nosprites();kprev=0xFFFF;
}
/* ---- front end ---- */
static void menu_vram(void){SMS_displayOff();nosprites();SMS_setSpriteMode(SPRITEMODE_NORMAL);load(HUD_BANK,HUD_ADDR,HT,HUD_TILES*32);SMS_loadSpritePalette(spr_pal);SMS_loadBGPalette(spr_pal);cls();}
/* own edge detection: a press is kept even if several frames passed while graphics loaded */
static u16 waitkey(void){u16 k;vsync();k=keys&~kprev;kprev=keys;return k;}
static u8 title(void){
  u16 i,idle=0;const u16*m;u8 c=0;
  SMS_displayOff();nosprites();SMS_loadBGPalette(ti_pal);SMS_loadSpritePalette(spr_pal);SMS_setBackdropColor(1);
  SMS_mapROMBank(TI_BANK);SMS_loadTiles((const void*)TI_ADDR,0,TI_TILES*32);
  m=(const u16*)(TI_ADDR+TI_TILES*32);SMS_setNextTileatXY(0,0);for(i=0;i<768;i++)SMS_setTile(*m++);
  snd_music(1);SMS_displayOn();
  for(;;){i=waitkey();SMS_setBGPaletteColor(0,(++c&32)?0x3F:0x10);if(i&PORT_A_KEY_1)break;if(++idle==720)return 1;}
  snd_tone(200,-4,14);return 0;
}
static void statbar(u8 y,const char*s,u8 v){u8 i;print(18,y,s);for(i=0;i<6;i++)SMS_setTile((HT+T_BAR+(i<v?9:5))|HUDATTR);}
static u8 car_select(void){
  u8 a=0,t=0,f=0,buf=0,x,y,ch=1;u16 k,tl;
  menu_vram();print(9,2,"CHOOSE A CAR");print(5,21,"LEFT/RIGHT      1 START");
  SMS_displayOn();
  for(;;){
    k=waitkey();
    if(k&PORT_A_KEY_LEFT){carsel=carsel?carsel-1:2;ch=1;}if(k&PORT_A_KEY_RIGHT){carsel=carsel==2?0:carsel+1;ch=1;}
    if(k&PORT_A_KEY_1){snd_tone(200,-4,14);return 1;}if(k&PORT_A_KEY_2)return 0;
    if(ch){ch=0;t=0;f=0;snd_tone(320,0,4);print(18,7,"< ");print(20,7,car_nm[carsel]);print(27,7,">");statbar(10,"GRIP ",bars[carsel][0]);statbar(12,"PUNCH",bars[carsel][1]);statbar(14,"HULL ",bars[carsel][2]);}
    /* spin the pre-rendered model: 96 tiles into the hidden half, then swap */
    x=carsel*12+a;SMS_mapROMBank(tt_bank[x]);tl=buf?256:352;
    SMS_loadTiles((const void*)(tt_addr[x]+((u16)f<<8)*2),tl+((u16)f<<4),512);
    if(++f==6){f=0;vsync();for(y=0;y<8;y++){SMS_setNextTileatXY(3,7+y);for(x=0;x<12;x++)SMS_setTile(tl+y*12+x);}buf=!buf;a=a==11?0:a+1;}
  }
}
static void minimap(u8 t){
  u8 x,y;const u16*m;SMS_displayOff();SMS_mapROMBank(mp_bank[t]);SMS_loadBGPalette(tr_pal+((u16)t<<4));SMS_loadTiles((const void*)mp_addr[t],256,180*32);
  m=(const u16*)(mp_addr[t]+180*32);for(y=0;y<12;y++){SMS_setNextTileatXY(6,5+y);for(x=0;x<20;x++)SMS_setTile(256+*m++);}SMS_displayOn();}
static u8 trk_select(void){
  u8 s=0,ch=1;u16 k;
  menu_vram();print(7,2,"CHOOSE A CIRCUIT");print(5,21,"LEFT/RIGHT      1 START");
  for(;;){
    if(ch){ch=0;minimap(s==3?fc%3:s);print(7,18,"<");print(9,18,trk_nm[s]);print(23,18,">");snd_tone(320,0,4);}
    k=waitkey();
    if(k&PORT_A_KEY_LEFT){s=(s-1)&3;ch=1;}if(k&PORT_A_KEY_RIGHT){s=(s+1)&3;ch=1;}
    if(k&PORT_A_KEY_1){cup=s==3;trk=cup?0:s;return 1;}if(k&PORT_A_KEY_2)return 0;
  }
}
static void p2(u8 v){u8 a=0;while(v>=10){v-=10;a++;}SMS_setTile((HT+(a?chr_map[a+16]:0))|HUDATTR);SMS_setTile((HT+chr_map[v+16])|HUDATTR);}
static void results(u8 final){
  u8 i,j,t;
  if(!final){ /* finishing order: player holds frank, rivals by distance covered */
    for(i=0;i<NR;i++)order[i]=i;
    for(i=0;i<NR;i++)for(j=i+1;j<NR;j++)if(rpos[order[j]]>rpos[order[i]]){t=order[i];order[i]=order[j];order[j]=t;}
    for(i=NR;i>=frank;i--)order[i]=order[i-1];
    order[frank-1]=NR; for(i=0;i<6;i++)pts[order[i]]+=ptab[i];
  }else{ for(i=0;i<6;i++)order[i]=i; for(i=0;i<6;i++)for(j=i+1;j<6;j++)if(pts[order[j]]>pts[order[i]]||(pts[order[j]]==pts[order[i]]&&order[j]==NR)){t=order[i];order[i]=order[j];order[j]=t;} }
  menu_vram();
  print(9,2,final?"HAVOC CUP TABLE":trk_nm[trk]);
  for(i=0;i<6;i++){t=order[i];SMS_setNextTileatXY(8,6+i*2);SMS_setTile((HT+chr_map[17+i])|HUDATTR);print(11,6+i*2,rv_nm[t]);SMS_setNextTileatXY(19,6+i*2);if(final||cup)p2(pts[t]);else p2(ptab[i]);print(22,6+i*2,"PTS");if(t==NR){print(5,6+i*2,">");print(26,6+i*2,"<");}}
  if(final)print(5,19,order[0]==NR?" YOU ARE CUP CHAMPION!":"  THE CUP GOT AWAY...");
  print(9,21,"PRESS BUTTON 1");SMS_displayOn();
  for(i=0;i<30;i++)waitkey(); while(!(waitkey()&PORT_A_KEY_1));
}
void main(void){
  u8 i;rnd=0xACE1;stream_setup();SMS_setFrameInterruptHandler(snd_isr);SMS_VDPturnOffFeature(VDPFEATURE_HIDEFIRSTCOL);
  for(;;){
    game_state=0;demo=0;if(title()){demo=1;demot=1500;carsel=(u8)rnd%3;trk=(u8)(rnd>>4)%3;menu_vram();game_state=3;race();demo=0;continue;}
    for(;;){game_state=1;if(!car_select())break;game_state=2;if(!trk_select())continue;
      for(i=0;i<6;i++)pts[i]=0;
      for(cup_round=0;;){
        game_state=3;race();SMS_loadSpritePalette(spr_pal);
        if(!finished)break;
        game_state=4;if(!cup)snd_music(1);results(0);
        if(!cup)break;
        if(++cup_round==3){results(1);break;} trk=cup_round;
      }
      snd_music(1);
      if(cup&&cup_round==3)break;
    }
  }
}
