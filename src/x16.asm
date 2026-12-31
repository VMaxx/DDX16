; ===========================================================================
;  X16 - start-up, the frame interrupt, VERA graphics, PSG sound, input
; ===========================================================================
; Layer 0 is the 3D view (cast.asm) and the auto-map: 8x8 tiles in 8 bits a
; pixel. The palette (tools\build_cast.py):
;   16n+3 C64 colour n (text and map)   0 black
;   from 1 on: the view, 32 colours in 6 shades, equal ones only once;
;   then 80 for the monsters and items (tools\build_art.py)
; Layer 1 is text; its colours are the same entries, n*16+3.

vaddr   .macro                  ; set the VERA address, step 1
        lda #<(\1)
        sta VERA_L
        lda #>(\1)
        sta VERA_M
        lda #VSTEP1 | ((\1) >> 16)
        sta VERA_H
        .endmacro

start
        sei
        cld
        ldx #$ff
        txs
        stz ROM_BANK            ; the KERNAL
        ldx #0                  ; clear the scratch pages and register copies
-       stz $0400,x
        stz $0500,x
        stz $0600,x
        stz $0700,x
        inx
        bne -
        ldx #$7f                ; and our zero page
-       stz $00,x
        dex
        cpx #$21
        bne -
        ldx #$a9
-       stz $00,x
        inx
        bne -
        lda #0
        jsr SETMSG
        cli
        ldx #0
-       lda loading,x
        beq +
        jsr CHROUT
        inx
        bne -
+       jsr load_data
        bcc +
        ldx #0                  ; no data file: say so and stop
-       lda nodata,x
        beq *
        jsr CHROUT
        inx
        bne -
+       jsr load_sounds
        lda #MAIN_BANK
        sta RAM_BANK
        lda #<$a000             ; clear bank 1
        sta gptr
        lda #>$a000
        sta gptr+1
        ldx #32
        ldy #0
        tya
-       sta (gptr),y
        iny
        bne -
        inc gptr+1
        dex
        bne -
        jsr video_init
        jsr sid_init
        lda #$5a
        sta rngA
        lda #$c3
        sta rngB
        lda #1
        sta fullscreen
        sei
        lda $0314
        sta oldirq
        lda $0315
        sta oldirq+1
        lda #<irq
        sta $0314
        lda #>irq
        sta $0315
        cli
        .if TEST
        lda #SAVE_BANK
        sta RAM_BANK
        lda #tknlen
        ldx #<tkname
        ldy #>tkname
        jsr SETNAM
        lda #>KEYS
        jsr load_at
        lda #MAIN_BANK
        sta RAM_BANK
        stz tk_ptr
        lda #>KEYS
        sta tk_ptr+1
        .endif
        jsr rd_check
        jsr intro
        jmp title

        .enc "none"
loading .text 13, "LOADING DARKDELVE...", 13, 0
nodata  .text 13, "CANNOT LOAD DDDATA.BIN", 13, 0
dataname .text "DDDATA.BIN"
datanlen = * - dataname
sndname .text "DDSOUND.BIN"
sndnlen = * - sndname
        .enc "game"
oldirq  .word 0

; DDDATA.BIN -> banks 2 and up; C=1 if it failed
load_data
        lda #DATA2_BANK
        sta RAM_BANK
        lda #datanlen
        ldx #<dataname
        ldy #>dataname
        jsr SETNAM
load_hdrless                    ; (also used by save.asm)
        lda #>$a000
load_at pha                     ; to page A of the bank
        lda #1
        ldx #8
        ldy #2                  ; no address in the file
        jsr SETLFS
        lda #0
        ldx #<$a000
        ply
        jmp LOAD

; DDSOUND.BIN -> banks 64 and up, if the machine has them and there is one
; (tools\build_sound.py). snd_on = 1 if so.
load_sounds
        sec
        jsr MEMTOP              ; A = number of RAM banks, 0 = 256
        dec a
        cmp #SND_BANK * 2 - 1
        bcc _no
        lda #SND_BANK
        sta RAM_BANK
        stz $a000
        lda #sndnlen
        ldx #<sndname
        ldy #>sndname
        jsr SETNAM
        jsr load_hdrless
        bcs _no
        lda #SND_BANK
        sta RAM_BANK
        lda $a000
        cmp #$44                ; "DDS", 3
        bne _no
        lda $a003
        cmp #3
        bne _no
        ldx #2
-       lda $a004,x
        sta snd_rate,x
        dex
        bpl -
        lda #1
        sta snd_on
_no     rts
snd_on   .byte 0
snd_rate .byte 0, 0, 0          ; of the sounds, the deaths, and an attack as a death

; A recorded sound goes from the RAM through VERA's queue of 4095 samples. The
; interrupt tops the queue up, 512 at most each time (a frame plays 267).
SND_VOL = 8                     ; 0-15, the volume of the recordings
smp_ptr = $f0                   ; the next sample is smp_ptr[smp_pos], in bank
smp_bank .byte 0                ; smp_bank (0: nothing to play)
smp_pos .byte 0
smp_left .byte 0                ; pages
smp_after .byte 0               ; effect + 1 to play after this one
smp_rate .byte 0
smp_fade .byte 0                ; frames left of a sound that fades out, or 0
FADE_LEN = 80                   ; it starts to fade when SND_VOL * 8 are left

; X = effect: C=1 if it has a recording, which starts. Interrupts are off.
smp_play
        lda snd_on
        beq _no
        lda RAM_BANK
        pha
        lda #SND_BANK
        sta RAM_BANK
        lda $a010,x
        beq _none
        jsr smp_set
        pla
        sta RAM_BANK
        jsr smp_quiet
        sec
        rts
_none   pla
        sta RAM_BANK
_no     clc
        rts

; X = effect, bank SND_BANK selected: it comes next into the queue
smp_set lda $a010,x
        sta smp_bank
        lda $a05a,x
        sta smp_ptr+1
        stz smp_ptr
        stz smp_pos
        lda $a0a4,x
        sta smp_left
        stz smp_after
        stz smp_fade
        lda #SND_VOL
        sta AUDIO_CTRL
        lda snd_rate
        cpx #SFX_DEATH
        bcc +
        lda snd_rate+1
+       sta smp_rate
        rts

; the recording that has just started is a dying monster's attack
smp_dying
        lda snd_rate+2
        sta smp_rate
        lda #FADE_LEN
        sta smp_fade
        rts

; X = effect: C=1 if it will be played after the present one. Keeps X.
smp_queue
        lda smp_bank
        beq _no
        lda RAM_BANK
        pha
        lda #SND_BANK
        sta RAM_BANK
        ldy $a010,x
        pla
        sta RAM_BANK
        tya
        beq _no
        txa
        inc a
        sta smp_after
        sec
        rts
_no     clc
        rts

smp_stop
        stz smp_bank
        stz smp_after
        jsr smp_quiet
        stz AUDIO_DATA          ; ends on silence: VERA holds the last sample
        stz AUDIO_DATA
        lda smp_rate
        sta AUDIO_RATE
        rts
smp_quiet
        stz AUDIO_RATE
        lda #$80 | SND_VOL
        sta AUDIO_CTRL
        rts

; from the interrupt; leaves another bank selected
smp_update
        lda smp_bank
        beq _rts
        lda smp_fade
        beq +
        dec smp_fade
        beq _faded
        lsr a
        lsr a
        lsr a
        cmp #SND_VOL
        bcs +
        sta AUDIO_CTRL
+       lda smp_bank
        sta RAM_BANK
        ldy smp_pos
        jsr _256
        lda smp_bank
        beq +
        jsr _256
+       sty smp_pos
        lda smp_rate
        sta AUDIO_RATE
_rts    rts
_faded  ldx smp_after           ; the next one, if there is one
        beq smp_stop
        dex
        lda #SND_BANK
        sta RAM_BANK
        jsr smp_set
        jmp smp_quiet
_256    ldx #0
_l      bit AUDIO_CTRL
        bmi _rts                ; full
        lda (smp_ptr),y
        sta AUDIO_DATA
        iny
        beq _page
_c      dex
        bne _l
        rts
_page   inc smp_ptr+1
        lda smp_ptr+1
        cmp #$c0
        bne +
        lda #$a0
        sta smp_ptr+1
        inc smp_bank
        lda smp_bank
        sta RAM_BANK
+       dec smp_left
        bne _c
        stz smp_bank            ; that was all,
        ldx smp_after           ; or there is another
        beq _rts
        dex
        lda #SND_BANK
        sta RAM_BANK
        jmp smp_set             ; (Y is 0, as smp_pos)

; ---------------------------------------------------------------------------
fl_bank .byte 0
fl_cnt  .word 0

fl_read lda fl_cnt
        ora fl_cnt+1
        beq _done
        lda fl_bank
        sta RAM_BANK
        lda (FL_FL)
        ldx #MAIN_BANK
        stx RAM_BANK
        sta (FL_RAM)
        inc FL_FL
        bne +
        inc FL_FL+1
        lda FL_FL+1
        cmp #$c0
        bne +
        lda #$a0                ; next bank
        sta FL_FL+1
        inc fl_bank
+       inc FL_RAM
        bne +
        inc FL_RAM+1
+       lda fl_cnt
        bne +
        dec fl_cnt+1
+       dec fl_cnt
        bra fl_read
_done   ldy #0
        rts

; ---------------------------------------------------------------------------
; the frame interrupt, at the start of the vertical blank (60 times a second)
irq     lda VERA_CTRL
        pha
        lda #4                  ; (glide.asm: VERA may be in the middle of a floor)
        sta VERA_CTRL
        lda FX_CTRL
        pha
        stz FX_CTRL
        stz VERA_CTRL
        lda VERA_L
        pha
        lda VERA_M
        pha
        lda VERA_H
        pha
        lda RAM_BANK
        pha
        lda #MAIN_BANK
        sta RAM_BANK
        lda intro_on            ; the splash picture is up
        bne _nodraw
        lda gflip               ; a new view is ready: show it
        beq +
        jsr show_view
+       jsr show_text
        lda VIC+$20             ; border flash
        and #$0f
        beq +
        asl a
        asl a
        asl a
        asl a
        ora #3
+       sta DC_BORDER
_nodraw dec ntscc               ; the game runs at 50 ticks a second
        bne +
        lda #6
        sta ntscc
        bne ++
+       inc frame
        jsr sfx_update
+       jsr smp_update
        lda #MAIN_BANK
        sta RAM_BANK
        jsr music_update        ; (every frame)
        lda lc_on               ; level change screen
        beq +
        jsr lc_anim
        .if TEST                ; (no keys are read then: a screenshot here)
        lda frame
        sec
        sbc lc_f0
        cmp #15
        bne +
        lda #1
        sta $9fb5
        .endif
+       jsr sid_play
        pla
        sta RAM_BANK
        pla
        sta VERA_H
        pla
        sta VERA_M
        pla
        sta VERA_L
        lda #4
        sta VERA_CTRL
        pla
        sta FX_CTRL
        pla
        sta VERA_CTRL
        jmp (oldirq)            ; keyboard and joystick, end of interrupt
ntscc   .byte 6

; swap to the view and sprites gfx_commit has prepared
show_view
        jsr cast_pal
        lda gback
        beq +
        lda #1
+       tax
        lda mapbases,x
        sta L0_MAPBASE
        #vaddr V_SPRATTR
        ldx #0
-       lda sprattr,x
        sta VERA_D0
        inx
        cpx #NSPR * 8
        bne -
        lda gback               ; now draw in the other set
        eor #1
        sta gback
        stz gflip
        rts
mapbases .byte V_MAPA >> 9, V_MAPB >> 9
gflip   .byte 0                 ; 1: a new view waits for the interrupt
gback   .byte 0                 ; the set to draw in, 0 or 1

; the text rows in use, and which layers are on
show_text
        lda fullscreen
        beq _game
        lda dcvideo
        ora #$20                ; layer 1 only
        sta DC_VIDEO
        lda #1
        sta textmode
        lda #>SCREEN2
        ldx #0
        ldy #25
        bra _rows
_game   lda dcvideo
        ora #$70                ; both layers and sprites
        ldx textmode
        beq _keep
        pha                     ; coming from a full page: blank rows 0-16
        stz textmode
        #vaddr V_TEXT
        ldx #17
_b      ldy #64
-       lda #32
        sta VERA_D0
        stz VERA_D0
        dey
        bne -
        dex
        bne _b
        pla
_keep   sta DC_VIDEO
        lda #>SCREEN
        ldx #17
        ldy #8
_rows   sty trows
        clc                     ; A = page of the screen, X = first row
        adc row40_hi,x
        sta _ch+2
        sec                     ; the colours, the same offset in COLRAM
        lda #>COLRAM
        adc row40_hi,x
        dec a
        sta _co+2
        lda row40_lo,x
        sta _ch+1
        sta _co+1
        txa                     ; V_TEXT + row * 128
        lsr a
        sta trow_m
        lda #0
        ror a
        sta trow_l
_r      lda trow_l
        sta VERA_L
        lda trow_m
        clc
        adc #>V_TEXT
        sta VERA_M
        lda #VSTEP1 | (V_TEXT >> 16)
        sta VERA_H
        ldx #0
_ch     lda $ffff,x
        sta VERA_D0
_co     ldy $ffff,x
        lda coltab,y
        sta VERA_D0
        inx
        cpx #40
        bne _ch
        lda _ch+1
        clc
        adc #40
        sta _ch+1
        sta _co+1
        bcc +
        inc _ch+2
        inc _co+2
+       lda trow_l
        eor #$80
        sta trow_l
        bmi +
        inc trow_m
+       dec trows
        bne _r
        rts
textmode .byte 1
trows   .byte 0
trow_l  .byte 0
trow_m  .byte 0
dcvideo .byte 0                 ; the output mode bits the KERNAL chose
coltab  .byte 0, range(1, 16) * 16 + 3  ; C64 colour -> palette index

; ---------------------------------------------------------------------------
video_init
        stz VERA_CTRL
        lda DC_VIDEO
        and #$0f
        sta dcvideo
        sta DC_VIDEO            ; dark until the first interrupt
        lda #64                 ; 320x240
        sta DC_HSCALE
        sta DC_VSCALE
        stz DC_BORDER
        lda #2                  ; DCSEL=1: 200 lines, 20 lines of border
        sta VERA_CTRL           ; above and below, as on a C64
        stz DC_HSTART
        lda #160
        sta DC_HSTOP
        lda #20
        sta DC_VSTART
        lda #220
        sta DC_VSTOP
        stz VERA_CTRL
        lda #$13                ; 64x32 tiles, 8bpp
        sta L0_CONFIG
        lda #V_MAPA >> 9
        sta L0_MAPBASE
        lda #V_TILES >> 9
        sta L0_TILEBASE
        lda #$18                ; 64x32, 1bpp, 256 text colours
        sta L1_CONFIG
        lda #V_TEXT >> 9
        sta L1_MAPBASE
        lda #(V_FONT >> 11) << 2
        sta L1_TILEBASE
        ldx #3
-       stz L0_HSCROLL,x
        stz L1_HSCROLL,x
        dex
        bpl -
        #vaddr V_TILES          ; clear $00000-$0ffff
        ldx #0
        ldy #0
-       stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        inx
        bne -
        iny
        cpy #64
        bne -
        #vaddr V_SPR            ; and the sprite pictures
        ldy #V_SPRSET * 2 / 1024
-       stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        inx
        bne -
        dey
        bne -
        #vaddr V_SPRATTR        ; all 128 sprites off
-       stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        inx
        bne -
        #vaddr V_PSG            ; silence
        ldx #64
-       stz VERA_D0
        dex
        bne -
        lda #DATA2_BANK          ; the auto-map's tiles
        sta RAM_BANK
        #vaddr V_TILES + VT_MM * 64
        ldx #0
        .for p := 0, p < 4, p += 1
-       lda mm_tiles8 + p * 256,x
        sta VERA_D0
        inx
        bne -
        .next
        lda #DATA2_BANK          ; the font: codes 0-63, then our glyphs
        sta RAM_BANK
        #vaddr V_FONT
-       lda font_text,x
        sta VERA_D0
        inx
        bne -
-       lda font_text+256,x
        sta VERA_D0
        inx
        bne -
-       lda glyphdata,x
        sta VERA_D0
        inx
        cpx #GLYPHBYTES
        bne -
        lda #MAIN_BANK
        sta RAM_BANK
        #vaddr V_MAPA           ; both maps: blank tiles everywhere
        ldy #16
        ldx #0
-       lda #<VT_BLANK
        sta VERA_D0
        lda #>VT_BLANK
        sta VERA_D0
        inx
        bne -
        dey
        bne -
        #vaddr V_TEXT
        ldy #8
-       lda #32
        sta VERA_D0
        stz VERA_D0
        inx
        bne -
        dey
        bne -
        jmp cast_init           ; the view's tiles, and the palette

; ---------------------------------------------------------------------------
; the rest of a new picture: the auto-map; then the interrupt swaps it in,
; all at once
mm_dirty .byte 0

gfx_commit
        lda mm_dirty
        beq +
        stz mm_dirty
        lda #>V_MAPA            ; the auto-map goes in both maps
        jsr put_mmap
        lda #>V_MAPB
        jsr put_mmap
+
        .if TEST
        sec
        lda $9fb8
        sbc tcyc
        lda $9fb9
        sbc tcyc+1
        tax
        lda $9fba
        sbc tcyc+2
        sta $9fba
        stx $9fb9
        .endif
        lda #1
        sta gflip
        rts

put_mmap
        sta gptr+1
        lda #24 * 2             ; from column 24
        sta gptr
        ldx #0
_row    lda gptr
        sta VERA_L
        lda gptr+1
        sta VERA_M
        lda #VSTEP1
        sta VERA_H
-       lda MMTILE,x
        sta VERA_D0             ; (VT_MM = 768: the low byte is 0-15)
        lda MMCOL,x
        asl a
        asl a
        asl a
        asl a
        ora #>VT_MM
        sta VERA_D0
        inx
        txa
        and #15
        bne -
        lda gptr
        eor #$80
        sta gptr
        bmi +
        inc gptr+1
+       cpx #0
        bne _row
        rts
        .cerror (<VT_MM) != 0

sprattr .fill NSPR * 8, 0            ; (things.asm)

; ---------------------------------------------------------------------------
; the SID's three voices, played by three PSG voices. The PSG has no
; envelopes, so they are done here, once a frame. Its volume steps are
; logarithmic, which makes a SID decay a straight line.
sid_trig .fill 21, 0            ; not 0: a new note (index 0, 7, 14)
ev_lo   .fill 21, 0             ; volume 0-63, with 8 bits of fraction
ev_hi   .fill 21, 0
ev_st   .fill 21, 0             ; 0 release, 1 attack, 2 decay and sustain
sfr     .word 0
sft     .word 0

sid_play
        lda mf_on               ; a song has the PSG
        beq +
        rts
+
        #vaddr V_PSG
        ldx #0
_voice  lda SID+$04,x
        lsr a
        bcs _on
        stz ev_st,x             ; gate off: release
        stz sid_trig,x
        lda SID+$06,x
        and #15
        tay
        lda #0
        jsr _fall
        jmp _out
_on     lda sid_trig,x
        bne _new
        lda ev_st,x
        bne _run
_new    stz sid_trig,x
        lda #1
        sta ev_st,x
        stz ev_lo,x
        stz ev_hi,x
_run    lda ev_st,x
        cmp #1
        bne _decay
        lda SID+$05,x
        lsr a
        lsr a
        lsr a
        lsr a
        tay
        lda ev_lo,x
        clc
        adc att_lo,y
        sta ev_lo,x
        lda ev_hi,x
        adc att_hi,y
        sta ev_hi,x
        cmp #63
        bcc _out
        lda #63
        sta ev_hi,x
        stz ev_lo,x
        lda #2
        sta ev_st,x
        bra _out
_decay  lda SID+$06,x
        lsr a
        lsr a
        lsr a
        lsr a
        tay
        lda sus_vol,y
        pha
        lda SID+$05,x
        and #15
        tay
        pla
        jsr _fall
_out    lda SID+$00,x           ; pitch: SID * 0.164 = 1/8 + 1/32 + 1/128
        sta sfr
        lda SID+$01,x
        lsr a
        ror sfr
        lsr a
        ror sfr
        lsr a
        ror sfr
        sta sfr+1
        sta sft+1
        lda sfr
        sta sft
        jsr _add4
        jsr _add4
        lda SID+$04,x
        bpl +
        ldy #3                  ; noise: the SID's runs at 16 times the pitch
-       asl sfr
        rol sfr+1
        bcs _max
        dey
        bne -
        bra +
_max    lda #$ff
        sta sfr
        sta sfr+1
+       lda sfr
        sta VERA_D0
        lda sfr+1
        sta VERA_D0
        lda SID+$04,x
        and #$f0
        beq +                   ; no waveform: silent
        lda ev_hi,x
        beq +
        ora #$c0                ; left and right
+       sta VERA_D0
        lda SID+$04,x           ; waveform
        bmi _noise
        asl a
        bmi _pulse
        asl a
        bmi _saw
        lda #$bf                ; triangle
        bra _wf
_noise  lda #$ff
        bra _wf
_saw    lda #$7f
        bra _wf
_pulse  lda SID+$02,x           ; pulse width: 12 bits, 2048 = half
        sta sft
        lda SID+$03,x
        and #$0f
        cmp #8
        bcc +
        eor #$0f                ; wider than half sounds like narrower
        pha
        lda sft
        eor #$ff
        sta sft
        pla
+       asl sft                 ; bits 10-5
        rol a
        asl sft
        rol a
        asl sft
        rol a
_wf     sta VERA_D0
        txa
        clc
        adc #7
        tax
        cpx #21
        beq +
        jmp _voice
+       rts

_add4   lsr sft+1               ; sfr += (sft /= 4)
        ror sft
        lsr sft+1
        ror sft
        lda sfr
        clc
        adc sft
        sta sfr
        lda sfr+1
        adc sft+1
        sta sfr+1
        rts

_fall   sta _floor              ; volume down at rate Y, not below A
        lda ev_hi,x
        cmp _floor
        bcc _r                  ; already below
        lda ev_lo,x
        sec
        sbc dec_lo,y
        sta ev_lo,x
        lda ev_hi,x
        sbc dec_hi,y
        bcc _at
        cmp _floor
        bcs _set
_at     stz ev_lo,x
        lda _floor
_set    sta ev_hi,x
_r      rts
_floor  .byte 0

att_ms = [2, 8, 16, 24, 38, 56, 68, 80, 100, 250, 500, 800, 1000, 3000, 5000, 8000]
att_r = [16128, 16128, 16128, 11200, 7074, 4800, 3953, 3360, 2688, 1075, 538, 336, 269, 90, 54, 34]
dec_r = [16128, 16128, 8533, 5689, 3593, 2438, 2008, 1707, 1365, 546, 273, 171, 137, 46, 27, 17]
att_lo  .byte <att_r            ; volume steps * 256 per frame
att_hi  .byte >att_r
dec_lo  .byte <dec_r
dec_hi  .byte >dec_r
sus_vol .byte 0, 16, 28, 35, 40, 44, 47, 50, 52, 54, 56, 58, 59, 61, 62, 63

; ---------------------------------------------------------------------------
; keyboard and joystick
GETIN                           ; A = key or 0 (Z set when none)
        .if TEST
        jmp test_key
        .else
        jsr KGETIN
        cmp #0
        rts
        .endif

kbflush phx                     ; forget the keys typed so far
        phy
        .if !TEST
-       jsr KGETIN
        cmp #0
        bne -
        .endif
        stz keyq_n
        ply
        plx
        lda #0
        rts

; the first SNES controller. 1 = pressed:
;   A, jmove   bit 0 right, 1 left, 2 down, 3 up, 4 R, 5 L
;   jbtn       bit 7 B, 6 Y, 5 SELECT, 4 START, 3 A, 2 X
;   jpad       0 when none is plugged in
joyread phx
        phy
        .if TEST
        jsr test_pad
        .else
        lda #1
        jsr JOYGET
        .endif
        cpy #0
        bne _none
        eor #$ff                ; B Y SEL STA UP DN LT RT, 0 = pressed
        sta jmove
        and #$f0
        sta jbtn
        txa                     ; A X L R 1 1 1 1
        eor #$ff
        pha
        lsr a
        lsr a
        lsr a
        lsr a
        and #$0c
        tsb jbtn
        lda #$f0
        trb jmove
        pla
        and #$30
        tsb jmove
        lda #1
        sta jpad
        bra _done
_none   stz jmove
        stz jbtn
        stz jpad
_done   ply
        plx
        lda jmove
        rts
jmove   .byte 0
jbtn    .byte 0
jpad    .byte 0

        .if TEST
; test builds play the file TESTKEYS.BIN: (frames to wait, key) pairs; key $fe
; saves a frame to the emulator's GIF, $ff switches the machine off. $e0-$eb
; press a button of the controller for 4 frames, $f0-$fb for 60: B Y SELECT
; START up down left right A X L R
test_pad                        ; what JOYGET would return
        lda frame
        sec
        sbc tp_t
        cmp tp_len
        bcc +
        stz tp_lo
        stz tp_hi
        stz tp_len
+       lda tp_hi
        eor #$ff
        tax
        lda tp_lo
        eor #$ff
        ldy #0
        rts
tp_press                        ; A = $e0.. or $f0..
        stz tp_lo
        stz tp_hi
        ldy #4
        cmp #$f0
        bcc +
        ldy #60
+       sty tp_len
        and #$0f
        tax
        sec
-       ror tp_lo
        ror tp_hi
        dex
        bpl -
        lda frame
        sta tp_t
        rts
tp_lo   .byte 0
tp_hi   .byte 0
tp_t    .byte 0
tp_len  .byte 0

test_key
        phx
        phy
        ldy #SAVE_BANK
        sty RAM_BANK
        lda frame
        sec
        sbc tk_last
        cmp (tk_ptr)
        bcc _no
        lda frame
        sta tk_last
        ldy #1
        lda (tk_ptr),y
        pha
        lda tk_ptr
        clc
        adc #2
        sta tk_ptr
        bcc +
        inc tk_ptr+1
+       pla
        cmp #$fe
        bne +
        lda #1
        sta $9fb5
        bra _no
+       cmp #$e0
        bcc _key
        cmp #$ff
        beq +
        jsr tp_press
        bra _no
+       ldx #$42
        ldy #1
        lda #0
        jsr I2CWR
        bra *
_no     lda #0
_key    ldy #MAIN_BANK
        sty RAM_BANK
        ply
        plx
        cmp #0
        rts
tk_last .byte 0
        .enc "none"
tkname  .text "TESTKEYS.BIN"
tknlen = * - tkname
        .enc "game"
        .endif
