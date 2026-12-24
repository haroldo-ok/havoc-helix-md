#ifndef DATA_H
#define DATA_H
extern const unsigned int tr_len[];
extern const unsigned char tr_seam[];
extern const unsigned char tr_ib[];
extern const unsigned int tr_ia[];
extern const unsigned char tr_sb[];
extern const unsigned int tr_sa[];
extern const unsigned char tr_db[];
extern const unsigned char tr_pal[];
extern const unsigned char pl_bank[];
extern const unsigned int pl_mask[];
extern const unsigned char rv_bank[];
extern const unsigned int rv_mask[];
extern const unsigned int rv_ofs[];
extern const unsigned char rv_cat[];
extern const unsigned char rv_cols[];
extern const unsigned char rv_rows[];
extern const unsigned int rv_view[];
extern const unsigned char rv_sizefor[];
extern const unsigned char offs[];
extern const unsigned char spr_pal[];
extern const unsigned char chr_map[];
#define T_BAR 45
#define T_LINE 55
#define HUD_TILES 56
extern const unsigned char ti_pal[];
#define TI_TILES 440
extern const unsigned char tt_bank[];
extern const unsigned int tt_addr[];
extern const unsigned char mp_bank[];
extern const unsigned int mp_addr[];
#define FX_BANK 210
#define FX_ADDR 42048
#define HUD_BANK 210
#define HUD_ADDR 42368
#define TI_BANK 211
#define TI_ADDR 32768
extern const unsigned char mu_bank[];
extern const unsigned int mu_addr[];
extern const unsigned char mu_lbank[];
extern const unsigned int mu_laddr[];
#endif
