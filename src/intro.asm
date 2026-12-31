; ===========================================================================
;  INTRO - the credits, then the splash picture with the title music
; ===========================================================================
; The picture (SPLASH.BIN, 320x240 in 256 colours) is loaded straight into
; video memory behind the credits. It covers the game's tiles and sprites,
; so video_init runs again afterwards. The title music and the picture's
; colours (TITLE.BIN) are only needed here: they are loaded into the bank
; that saving uses later on. Without that file there is no music or picture.

CREDITS = 200                   ; the credits stay at least this long, in 1/50 s

intro
        jsr full_on
        lda #<page_credits
        sta ptr0
        lda #>page_credits
        sta ptr0+1
        jsr draw_page
        lda #SAVE_BANK
        sta RAM_BANK
        lda #ttlnlen
        ldx #<ttlname
        ldy #>ttlname
        jsr SETNAM
        jsr load_hdrless
        lda #MAIN_BANK          ; (C is kept)
        sta RAM_BANK
        bcs _quiet
        lda #MUS_TITLE
        jsr music_start
        lda frame
        sta lastframe
        lda #splnlen
        ldx #<splname
        ldy #>splname
        jsr SETNAM
        lda #1
        ldx #8
        ldy #2
        jsr SETLFS
        lda #2                  ; video memory, from $00000
        ldx #0
        ldy #0
        jsr LOAD
        bra +
_quiet  lda frame
        sta lastframe
        sec
+       php
        jsr kbflush
-       jsr getin               ; a key skips the wait
        bne +
        lda frame
        sec
        sbc lastframe
        cmp #CREDITS
        bcc -
+       plp
        bcs _end                ; no picture: on to the title page
        lda #1
        sta intro_on            ; the interrupt leaves the display alone
        stz VERA_CTRL
        lda dcvideo             ; dark while it changes
        sta DC_VIDEO
        lda #SPAL_BANK          ; its colours
        sta fl_bank
        lda #<SPAL_ADDR
        sta FL_FL
        lda #>SPAL_ADDR
        sta FL_FL+1
        stz fl_cnt
        lda #2
        sta fl_cnt+1
        lda #<VIEWBUF
        sta FL_RAM
        lda #>VIEWBUF
        sta FL_RAM+1
        jsr fl_read
        #vaddr V_PAL
        ldx #0
-       lda VIEWBUF,x
        sta VERA_D0
        inx
        bne -
-       lda VIEWBUF+256,x
        sta VERA_D0
        inx
        bne -
        lda #$07                ; layer 0: bitmap, 8bpp
        sta L0_CONFIG
        stz L0_TILEBASE         ; at $00000, 320 wide
        stz L0_HSCROLL+1
        lda #2
        sta VERA_CTRL           ; all 240 lines
        stz DC_VSTART
        lda #240
        sta DC_VSTOP
        stz VERA_CTRL
        lda dcvideo
        ora #$10
        sta DC_VIDEO
-       jsr waitkey
        cmp #$20
        bne -
        jsr music_stop
        lda #DATA2_BANK         ; behind the picture came the floor for the
        sta RAM_BANK            ; pictures on the way (glide.asm)
        jsr gl_vram1
        lda #MAIN_BANK
        sta RAM_BANK
        jsr video_init
        lda #DATA2_BANK
        sta RAM_BANK
        jsr gl_vram2
        lda #MAIN_BANK
        sta RAM_BANK
        stz intro_on
        rts
_end    jmp music_stop

intro_on .byte 0
        .enc "none"
splname .text "SPLASH.BIN"
splnlen = * - splname
ttlname .text "TITLE.BIN"
ttlnlen = * - ttlname
        .enc "game"

page_credits
        .byte 5, 13, 7
        .null "DARKDELVE X16"
        .byte 7, 7, 15
        .null "AN ORIGINAL DUNGEON CRAWL"
        .byte 8, 7, 15
        .null "FOR THE COMMANDER X16"
        .byte 12, 17, 3
        .null "MUSIC"
        .byte 14, 6, 1
        .null format("%cOPENING 03%c AND %cOPENING 02%c", 34, 34, 34, 34)
        .byte 15, 10, 1
        .null "FROM FANTASY MUSICA"
        .byte 16, 12, 15
        .null "BY BEAU BUCKLEY"
        .byte 17, 9, 15
        .null "LICENSED CC BY-SA 4.0"
        .byte 18, 6, 12
        .null "ARRANGED FOR THE YM2151 + PSG"
        .byte $ff
