/* Tear-free pre-rendered 3D stream.
   record = { slot, 32 bytes }*  [0xFE = continue in next bank]  0xFF  fast-runs 0  paced-runs 0
   Uploads touch only tile slots that are not on screen; the name table is then flipped in one VBlank. */
#include "SMSlib.h"
#include "game.h"
unsigned char st_bank,st_ready; unsigned int st_ptr;
#define NTBLK ((unsigned char*)0xDD00)
extern void nf1(void);
void stream_setup(void){
  unsigned char i,*p=NTBLK;
  for(i=0;i<32;i++){*p++=0xED;*p++=0xA3;*p++=0xD3;*p++=0xBE;}      /* outi ; out (0xBE),a */
  *p++=0xC3;*p++=(unsigned char)(unsigned int)nf1;*p=(unsigned char)((unsigned int)nf1>>8);
}
static void nt_flip(void) __naked{
__asm
  ld a,(_st_bank)
  ld (0xFFFF),a
  ld hl,(_st_ptr)
  ld c,#0xBE
  ld d,#0xDD
  di
_nf1::
  ld e,(hl)
  inc hl
  ld a,e
  or a
  jr z,2$
  ld a,(hl)
  out (0xBF),a
  inc hl
  ld a,(hl)
  out (0xBF),a
  inc hl
  ld a,#1
  push de
  ret
2$:
  ld a,(hl)
  inc hl
  or a
  jr z,4$
  ld b,a
  ld a,(hl)
  out (0xBF),a
  inc hl
  ld a,(hl)
  out (0xBF),a
  inc hl
  ld a,#1
3$:
  outi
  nop
  nop
  nop
  nop
  out (0xBE),a
  nop
  jp nz,3$
  jp 2$
4$:
  ei
  ld (_st_ptr),hl
  xor a
  ld (_st_ready),a
  ret
__endasm;
}
void stream_flip(void){nt_flip();}
/* upload the rest of the record: 28-cycle spacing, safe while the picture is being drawn */
void stream_up(void) __naked{
__asm
  ld a,(_st_ready)
  or a
  ret nz
  ld a,(_st_bank)
  ld (0xFFFF),a
  ld hl,(_st_ptr)
1$:
2$:
  ld a,(hl)
  inc hl
  cp a,#0xFE
  jp z,6$
  jp nc,7$
  ld e,a
  rrca
  rrca
  rrca
  ld d,a
  and #0xE0
  ld c,a
  ld a,d
  and #0x1F
  or #0x60
  ld b,a
  ld a,c
  di
  out (0xBF),a
  ld a,b
  out (0xBF),a
  ei
  ld c,#0xBE
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  outi
  nop
  nop
  nop
  jp 1$
6$:
  ld a,(_st_bank)
  inc a
  ld (_st_bank),a
  ld (0xFFFF),a
  ld hl,#0x8000
  jp 2$
7$:
  ld a,#1
  ld (_st_ready),a
  ld (_st_ptr),hl
  ret
__endasm;
}
