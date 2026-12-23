; ===========================================================================
;  MUSIC - plays the songs made by tools\build_music.py (format there) on the
;  YM2151, with the X16 ROM's instruments, and on the 16 PSG voices
; ===========================================================================
; music_update runs from the frame interrupt. While a song is on it has the
; whole PSG; sid_play (the sound effects) waits until music_stop.

MUS_DEAD  = 0                   ; song numbers
MUS_WIN   = 1
MUS_TITLE = 2

AUDIO_BANK = $0a                ; ROM bank and calls of the audio code
ym_init      = $c063
ym_loadpatch = $c069
ym_playdrum  = $c06f
ym_playnote  = $c072
ym_setatten  = $c075
ym_setpan    = $c07e
ym_release   = $c084

music_start                     ; A = song
        pha
        jsr music_stop
        plx
        lda song_bank,x
        sta mus_bank
        lda song_lo,x
        sta mus_ptr
        lda song_hi,x
        sta mus_ptr+1
        jsr mus_get
        sta mus_loop
        ldx #0                  ; the voices' setup
-       phx
        jsr mus_get
        plx
        sta mu_patch,x
        inx
        cpx #16
        bne -
        ldy #6                  ; PSG: 6 tables of 16 bytes
        ldx #0
-       phx
        phy
        jsr mus_get
        ply
        plx
        sta mu_wave,x
        inx
        cpx #6*16
        bne -
        lda #AUDIO_BANK
        sta ROM_BANK
        ldx #7
-       phx
        lda mu_patch,x
        tay
        txa
        pha
        tya
        tax
        pla
        sec                     ; a patch from the ROM
        jsr ym_loadpatch
        plx
        phx
        lda mu_pan,x
        tay
        txa
        pha
        tya
        tax
        pla
        jsr ym_setpan
        plx
        dex
        bpl -
        stz ROM_BANK
        lda #MAIN_BANK
        sta RAM_BANK
        lda mus_ptr             ; a loop comes back to here
        sta mus_top
        lda mus_ptr+1
        sta mus_top+1
        lda mus_bank
        sta mus_topb
        stz mus_wait
        lda #1
        sta mf_on
        rts

music_stop                      ; silence, back to sound effects
        php
        sei
        stz mf_on
        stz sfx_timer
        jsr smp_stop
        lda #AUDIO_BANK
        sta ROM_BANK
        jsr ym_init
        stz ROM_BANK
        lda #MAIN_BANK
        sta RAM_BANK
        ldx #15
-       stz mu_ehi,x
        stz mu_elo,x
        stz mu_est,x
        stz mu_atn,x
        dex
        bpl -
        lda VERA_L              ; the interrupted code may be using VERA
        pha
        lda VERA_M
        pha
        lda VERA_H
        pha
        #vaddr V_PSG
        ldx #64
-       stz VERA_D0
        dex
        bne -
        pla
        sta VERA_H
        pla
        sta VERA_M
        pla
        sta VERA_L
        jsr sid_init
        plp
        rts

; next byte of the song (A); leaves bank mus_bank selected
mus_get lda mus_bank
        sta RAM_BANK
        lda (mus_ptr)
        inc mus_ptr
        bne +
        inc mus_ptr+1
        ldx mus_ptr+1
        cpx #$c0
        bne +
        ldx #$a0
        stx mus_ptr+1
        inc mus_bank
+       cmp #0
        rts

; mf_on: 0 off, 1 playing, 2 the song is over and its last notes fade
music_update
        lda mf_on
        bne +
        rts
+       cmp #1
        bne _env
        lda #AUDIO_BANK
        sta ROM_BANK
        lda mus_wait
        beq _next
        dec mus_wait
        jmp _done
_next   jsr mus_get
        bpl _event
        cmp #$ff
        beq _end
        and #$7f                ; $80+n: n+1 frames, this one included
        sta mus_wait
        jmp _done
_end    lda mus_loop
        bne +
        inc mf_on
        jmp _done
+       lda mus_top
        sta mus_ptr
        lda mus_top+1
        sta mus_ptr+1
        lda mus_topb
        sta mus_bank
        jmp _next
_event  cmp #$08
        bcc _fmon
        cmp #$20
        bcc _psgon
        cmp #$28
        bcc _fmoff
        cmp #$40
        bcc _psgoff
        cmp #$48
        bcc _fmatt
        cmp #$60
        bcc _psgatt
        cmp #$68
        bcc _fmpan
        and #7                  ; drum
        pha
        jsr mus_get
        tax
        pla
        jsr ym_playdrum
        bra _next
_fmon   pha
        jsr mus_get
        tax                     ; the key code
        pla
        ldy #0
        clc                     ; trigger it
        jsr ym_playnote
        bra _next
_fmoff  and #7
        jsr ym_release
        bra _next
_fmatt  and #7
        pha
        jsr mus_get
        tax
        pla
        jsr ym_setatten
        jmp _next
_fmpan  and #7
        pha
        jsr mus_get
        tax
        pla
        jsr ym_setpan
        jmp _next
_psgon  sec
        sbc #8
        pha
        jsr mus_get
        plx
        sta mu_flo,x
        phx
        jsr mus_get
        plx
        sta mu_fhi,x
        lda #1                  ; attack, from where the last note is
        sta mu_est,x
        jmp _next
_psgoff sec
        sbc #$28
        tax
        stz mu_est,x
        jmp _next
_psgatt sec
        sbc #$48
        pha
        jsr mus_get
        plx
        sta mu_atn,x
        jmp _next
_done   stz ROM_BANK
        lda #MAIN_BANK
        sta RAM_BANK

; the PSG: envelopes and vibrato, every frame
_env    lda mus_vib
        inc a
        cmp #10
        bcc +
        lda #0
+       sta mus_vib
        #vaddr V_PSG
        ldx #0
_voice  stz mus_t
        lda mu_est,x
        beq _rel
        cmp #1
        bne _dec
        lda mu_a,x              ; attack
        jsr mu_x16
        adc mu_elo,x
        sta mu_elo,x
        lda mus_t
        adc mu_ehi,x
        cmp #63
        bcc _set
        inc mu_est,x
        lda #63
        bra _set
_dec    lda mu_s,x              ; decay down to the sustain level
        cmp mu_ehi,x
        bcs _out
        lda mu_d,x
        bra _down
_rel    lda mu_ehi,x
        beq _out
        lda mu_r,x
_down   jsr mu_x16              ; mus_t:A = steps down
        sta mus_u
        lda mu_elo,x
        sec
        sbc mus_u
        sta mu_elo,x
        lda mu_ehi,x
        sbc mus_t
        bcs _set
        lda #0
_set    sta mu_ehi,x
_out    lda mu_ehi,x            ; volume; 0: leave the pitch alone
        sec
        sbc mu_atn,x
        beq _quiet
        bcs _loud
_quiet  lda VERA_D0             ; (reading steps past a register)
        lda VERA_D0
        stz VERA_D0
        bra _wave
_loud   sta mus_u
        lda mu_flo,x
        ldy #0
        lda mu_p,x              ; vibrato: +-7 cents, 6 times a second
        lsr a
        bcc _flat
        ldy mus_vib
        lda mu_fhi,x
        lsr a                   ; frequency / 512, the unit
        inc a
        sta mus_t
        lda #0
        cpy #5
        bcs _below
        ldy mus_vib
        lda vibtab,y
        tay
        lda #0
-       dey
        bmi +
        clc
        adc mus_t
        bra -
+       clc
        adc mu_flo,x
        sta VERA_D0
        lda mu_fhi,x
        adc #0
        bra _fhi
_below  lda vibtab,y
        tay
        lda #0
-       dey
        bmi +
        clc
        adc mus_t
        bra -
+       sta mus_t
        lda mu_flo,x
        sec
        sbc mus_t
        sta VERA_D0
        lda mu_fhi,x
        sbc #0
        bra _fhi
_flat   lda mu_flo,x
        sta VERA_D0
        lda mu_fhi,x
_fhi    sta VERA_D0
        lda mu_p,x
        and #$c0
        ora mus_u
        sta VERA_D0
_wave   lda mu_wave,x
        sta VERA_D0
        inx
        cpx #16
        beq +
        jmp _voice
+       rts

mu_x16  stz mus_t               ; mus_t:A = A * 16, C = 0
        asl a
        rol mus_t
        asl a
        rol mus_t
        asl a
        rol mus_t
        asl a
        rol mus_t
        clc
        rts

vibtab  .byte 0, 1, 2, 2, 1, 0, 1, 2, 2, 1      ; up, then down
