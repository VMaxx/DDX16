; ===========================================================================
;  Commander X16: memory map, hardware registers and KERNAL calls
; ===========================================================================
; The game code still draws as it did on the C64: into a character screen, a
; colour screen, sprite blocks and copies of the VIC and SID registers. Here
; these are ordinary RAM, and x16.asm shows them with VERA.
;
; $0400-$06ff  scratch (main.asm)
; $0700-$07ff  the VIC and SID register copies, sprite pointers
; $0801-$9eff  the program, its tables, then buffers and the game state
; $a000-$bfff  banked RAM:
;   bank 1     screens, the level map (selected nearly always)
;   bank 2     map tiles, font, glyphs
;   bank 3 on  the 3D view: rays, textures, drawing code (gen\cast.asm); then
;              the monsters' and items' pictures, levels, songs (gen\datadir.asm)
;   bank 63    the saved game on its way to and from the SD card; before the
;              game starts, the title music and splash colours (TITLE.BIN)
;   bank 64 on the recorded sounds, on a machine with 1 MB (DDSOUND.BIN)

RAM_BANK = $00
ROM_BANK = $01

MAIN_BANK = 1
DATA2_BANK = 2
SAVE_BANK = 63
SND_BANK = 64
KEYS    = $be00                 ; test builds: the key script, at the end of that bank

; bank 1
SCREEN  = $a000                 ; game screen (only text rows 17-24 are shown)
SCREEN2 = $a400                 ; full-screen text pages (title, inventory, ...)
COLRAM  = $a800                 ; text colours of both
MMTILE  = $ae00                 ; auto-map: 16x16 tiles
MMCOL   = $af00                 ; and their colours
map     = $bc00                 ; the current level, page aligned

; low memory
VIC     = $0700                 ; copy of $d000-$d02e
SID     = $0740                 ; copy of $d400-$d418

; VERA
AUDIO_CTRL = $9f3b             ; write: bit 7 empties the queue, bits 0-3 volume
AUDIO_RATE = $9f3c              ; (read: bit 7 the queue is full)
AUDIO_DATA = $9f3d
VERA_L    = $9f20
VERA_M    = $9f21
VERA_H    = $9f22               ; bit 0: address bit 16, bits 4-7: step
VERA_D0   = $9f23
VERA_CTRL = $9f25
DC_VIDEO  = $9f29               ; DCSEL=0
DC_HSCALE = $9f2a
DC_VSCALE = $9f2b
DC_BORDER = $9f2c
FX_CTRL   = $9f29               ; DCSEL=2
FX_TILEBASE = $9f2a
FX_MAPBASE = $9f2b
FX_MULT   = $9f2c
FX_XINC_L = $9f29               ; DCSEL=3
FX_XINC_H = $9f2a
FX_YINC_L = $9f2b
FX_YINC_H = $9f2c
FX_XPOS_L = $9f29               ; DCSEL=4
FX_XPOS_H = $9f2a
FX_YPOS_L = $9f2b
FX_YPOS_H = $9f2c
FX_XPOS_S = $9f29               ; DCSEL=5
FX_YPOS_S = $9f2a
FX_CACHE  = $9f29               ; DCSEL=6: 4 bytes
VERA_D1   = $9f24
DC_HSTART = $9f29               ; DCSEL=1
DC_HSTOP  = $9f2a
DC_VSTART = $9f2b
DC_VSTOP  = $9f2c
L0_CONFIG = $9f2d
L0_MAPBASE = $9f2e
L0_TILEBASE = $9f2f
L0_HSCROLL = $9f30
L1_CONFIG = $9f34
L1_MAPBASE = $9f35
L1_TILEBASE = $9f36
L1_HSCROLL = $9f37
VSTEP1  = $10                   ; VERA_H: step 1

; video memory. The view and the sprites have two sets, one shown and one
; being drawn; they are swapped in the vertical blank.
; (The splash picture uses $00000-$12bff before the game starts.)
V_TILES = $00000                ; 8bpp tiles: 0-383 view A, 384-767 view B,
V_VIEWSET = $6000               ;   (B is this much further on)
VT_MM   = 768                   ;   768-783 auto-map
VT_BLANK = 784
V_FMAP  = $0c800                ; glide.asm: the floor as a map of 8x8 squares of 4x4 tiles,
V_FTILE1 = $0cc00               ;   its tiles in the second shade (and the ceiling's map)
V_MAPA  = $0e000                ; layer 0 maps, 64x32
V_MAPB  = $0f000
V_TEXT  = $1a000                ; layer 1 map, 64x32
V_FONT  = $1b000                ; 1bpp
V_SPR   = $10000                ; the monsters and items in view (things.asm)
V_SPRSET = $5000                ;   and set B this much further on
V_BOSS  = $1b800                ; the rest of a boss up close (boss.asm): 5K
V_BOSSSET = $1400               ;   and set B this much further on
V_FTILE0 = $1e400               ; the floor's tiles in the nearest shade
V_MUL   = $1f800                ; products of VERA's multiplier, 384 bytes
V_PSG   = $1f9c0
V_PAL   = $1fa00
V_SPRATTR = $1fc00

; KERNAL
KGETIN = $ffe4
MEMTOP = $ff99
SETLFS = $ffba
SETNAM = $ffbd
LOAD   = $ffd5
SETMSG = $ff90
CHROUT = $ffd2
BSAVE  = $feba
JOYGET = $ff56
ENTROPY = $fecf
I2CWR  = $fec9

; reading the data banks: fl_read copies fl_cnt bytes from (fl_bank, FL_FL),
; FL_FL in $a000-$bfff, to FL_RAM (low memory or bank 1). All three move on.
FL_FL    = $e0                  ; zero page, 2 bytes
FL_RAM   = $e2                  ; zero page, 2 bytes
vsrc     = $e4                  ; interrupt only
vcol     = $e6                  ; interrupt only
gptr     = $e8                  ; gfx_commit, copy_view
gcnt     = $ea
gtmp     = $eb
mus_ptr  = $ee                  ; music.asm: next byte of the song
tk_ptr   = $ec                  ; test builds: the key script
