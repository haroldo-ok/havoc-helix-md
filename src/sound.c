/* Soundtrack player, runs from the frame interrupt.
   Songs are register streams (tools/music.py): a change mask per frame, then the bytes that changed.
   Sound effects borrow a voice: ch1 for beeps, ch3 for crashes, ch2 for the optional engine note.
   Shadow copies let the music resume cleanly when a voice is handed back. */
#include "SMSlib.h"
#include "game.h"
#include "data.h"
__sfr __at 0x7F PSG;
volatile u8 vb; u16 eng_per; u8 eng_vol,eng_on;
u8 mus,mbank,mlb,msv; u16 mptr,mla;          /* playing?, position, loop point */
u8 mu1,mu2,mu3;                              /* voices currently borrowed */
u8 sh1[3],sh2[3],sh3; static u8 nz,nzm,tn,wob; static u16 tper; static s8 tsl;
static void tone(u8 ch,u16 p){PSG=0x80|ch|((u8)p&15);PSG=(u8)(p>>4)&63;}
void snd_music(u8 m){
  mus=0;m--;mbank=mu_bank[m];mptr=mu_addr[m];mlb=mu_lbank[m];mla=mu_laddr[m];
  sh1[0]=0x80|0x20;sh2[0]=0x80|0x40;sh1[1]=sh2[1]=1;sh1[2]=0xBF;sh2[2]=0xDF;sh3=0xFF;
  PSG=0x9F;PSG=0xBF;PSG=0xDF;PSG=0xFF;mus=1;}
void snd_noise(u8 mode,u8 len){nz=0;nzm=mode;nz=len;}
void snd_tone(u16 per,s8 slide,u8 len){tn=0;tper=per;tsl=slide;tn=len;}
static void play(void) __naked{
__asm
  ld a,(0xFFFF)
  ld (_msv),a
  ld a,(_mbank)
  ld (0xFFFF),a
  ld hl,(_mptr)
1$:
  ld a,(hl)
  inc hl
  cp a,#0x80
  jr z,20$
  cp a,#0x81
  jr z,21$
  ld c,a
  or a
  jp z,19$
  rr c
  jr nc,2$
  ld a,(hl)
  out (0x7F),a
  inc hl
  ld a,(hl)
  out (0x7F),a
  inc hl
2$:
  rr c
  jr nc,3$
  ld a,(hl)
  out (0x7F),a
  inc hl
3$:
  ld a,(_mu1)
  ld b,a
  ld de,#_sh1
  call 30$
  ld a,(_mu2)
  ld b,a
  ld de,#_sh2
  call 30$
  ld a,(_mu3)
  ld b,a
  rr c
  jr nc,19$
  ld a,(hl)
  inc hl
  ld (_sh3),a
  ld e,a
  ld d,#0
  rr c
  jr nc,5$
  ld d,(hl)
  inc hl
5$:
  ld a,b
  or a
  jr nz,19$
  ld a,d
  or a
  jr z,6$
  out (0x7F),a
6$:
  ld a,e
  out (0x7F),a
19$:
  ld (_mptr),hl
  ld a,(_msv)
  ld (0xFFFF),a
  ret
20$:
  ld a,(_mbank)
  inc a
  ld hl,#0x8000
  jr 22$
21$:
  ld a,(_mlb)
  ld hl,(_mla)
22$:
  ld (_mbank),a
  ld (0xFFFF),a
  jr 1$
30$:
  rr c
  jr nc,32$
  ld a,(hl)
  inc hl
  ld (de),a
  inc de
  call 40$
  ld a,(hl)
  inc hl
  ld (de),a
  inc de
  call 40$
  jr 33$
32$:
  inc de
  inc de
33$:
  rr c
  ret nc
  ld a,(hl)
  inc hl
  ld (de),a
40$:
  push af
  ld a,b
  or a
  jr nz,41$
  pop af
  out (0x7F),a
  ret
41$:
  pop af
  ret
__endasm;
}
void snd_isr(void){
  vb++;
  if(mus)play();
  if(tn){mu1=1;tone(0x20,tper);tper+=tsl;PSG=0xB3;tn--;}
  else if(mu1){mu1=0;PSG=sh1[0];PSG=sh1[1];PSG=mus?sh1[2]:0xBF;}
  if(nz){mu3=1;PSG=0xE0|nzm;PSG=0xF0|(nz>28?0:(u8)(14-(nz>>1)));nz--;}
  else if(mu3){mu3=0;PSG=0xFF;}
  if(eng_on&&eng_vol){mu2=1;wob=(wob+5)&15;tone(0x40,eng_per+wob);PSG=0xD0|(15-eng_vol);}
  else if(mu2){mu2=0;PSG=sh2[0];PSG=sh2[1];PSG=mus?sh2[2]:0xDF;}
}
