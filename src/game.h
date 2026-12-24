#ifndef GAME_H
#define GAME_H
typedef unsigned char u8; typedef unsigned int u16; typedef signed char s8; typedef int s16;
extern u8 st_bank,st_ready; extern u16 st_ptr;
void stream_setup(void); void stream_flip(void); void stream_up(void);
void snd_isr(void); void snd_music(u8 m); void snd_noise(u8 mode,u8 len); void snd_tone(u16 per,s8 slide,u8 len);
extern volatile u8 vb; extern u16 eng_per; extern u8 eng_vol,eng_on;
#endif
