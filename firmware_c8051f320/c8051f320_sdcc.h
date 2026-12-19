// Minimal C8051F320 register definitions for SDCC: only what main.c uses.
// Keil builds keep using <C8051F320.h>. Addresses match the SFR writes in
// Alarma_XPort_8051F320.hex (the Keil build) and the C8051F32x datasheet.
#ifndef C8051F320_SDCC_H
#define C8051F320_SDCC_H

__sfr __at (0x80) P0;
__sfr __at (0x88) TCON;
__sfr __at (0x89) TMOD;
__sfr __at (0x8D) TH1;
__sfr __at (0x8E) CKCON;
__sfr __at (0x90) P1;
__sfr __at (0x98) SCON0;
__sfr __at (0x99) SBUF0;
__sfr __at (0xA0) P2;
__sfr __at (0xA4) P0MDOUT;
__sfr __at (0xB2) OSCICN;
__sfr __at (0xD9) PCA0MD;
__sfr __at (0xE1) XBR0;
__sfr __at (0xE2) XBR1;
__sfr __at (0xF1) P0MDIN;
__sfr __at (0xF2) P1MDIN;
__sfr __at (0xF3) P2MDIN;

__sbit __at (0x98) RI0;   // SCON0.0
__sbit __at (0x99) TI0;   // SCON0.1
__sbit __at (0x8E) TR1;   // TCON.6

#endif
