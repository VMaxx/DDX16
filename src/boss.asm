; ===========================================================================
;  BOSS - a monster of 96 x 96 up close, on one level only
; ===========================================================================
; A sprite is 64 x 64 at most, so up close the boss is four of them:
;       A 64x64  B 32x64        A is in the slot's own video memory, the others
;       C 64x32  D 32x32        in V_BOSS.
; It is drawn as if it stood 2/3 of a square away: half as big again as other
; monsters, and lower down. 2 and 3 squares away it is an ordinary picture of
; 48 or 36 lines.
;
; Its pictures (BOSS.BIN, from tools\build_art.py) are only in memory on its
; level. There they take the place of monsters the level does not have;
; BOSSOUT.BIN has those, for the way out. Without the files it looks like the
; monster before it in the list.

boss_in .byte 0                 ; 1: its pictures are in memory
boss_wall .byte 64, 48, 24, 16  ; half the height of a wall as far off as it looks
boss_dy .byte 0, 0, 8, 5        ; and how much lower the floor is there

        .if PIC_BOSS < 255
        .enc "none"
bossname .text "BOSS.BIN"
bossnlen = * - bossname
boutname .text "BOSSOUT.BIN"
boutnlen = * - boutname
        .enc "game"

; on the way into a level: fetch its pictures, or put the others back
boss_level
        lda p_lvl
        eor #BOSS_LVL
        ora rd_on
        beq _here
        lda boss_in
        beq _ok
        lda #boutnlen
        ldx #<boutname
        ldy #>boutname
        jsr _load
        bcs _ok                 ; (try again on the next level)
        stz boss_in
_ok     rts
_here   lda boss_in
        bne _ok
        lda #bossnlen
        ldx #<bossname
        ldy #>bossname
        jsr _load
        bcs _ok
        inc boss_in
        rts
_load   jsr SETNAM
        lda #BOSS_BANK
        sta RAM_BANK
        jsr load_hdrless
        lda #MAIN_BANK          ; (C is kept)
        sta RAM_BANK
        rts

; slot X: C=1 if it is the boss up close; else A = its picture
boss_check
        lda s_pic,x
        cmp #PIC_BOSS
        bcc _no
        cmp #PIC_BOSS + 4
        bcs _no
        ldy boss_in
        bne +
        sbc #3                  ; (C = 0) no pictures: the monster before it
_no     clc
        rts
+       cmp #PIC_BOSS + 2
        bcc _near
        pha                     ; further off: stand it on its own floor
        ldy th_d
        lda boss_dy,y
        sta s_dy,x
        pla
        clc
        rts
_near   sec
        rts

; A = how long the monster atk_m shows its attack
BOSS_T  = 24
boss_time
        ldy atk_m
        lda m_type,y
        cmp #PIC_BOSS / 4 + 1
        beq +
        lda #16
        rts
+       lda #BOSS_T
        rts

; after dec atk_t: C=1 when the boss's next attack picture is due. Keeps Z.
boss_step
        php
        ldy atk_m
        lda m_type,y
        cmp #PIC_BOSS / 4 + 1
        bne _no
        lda atk_t
        cmp #BOSS_T * 2 / 3
        beq _yes
        cmp #BOSS_T / 3
        beq _yes
_no     plp
        clc
        rts
_yes    plp
        sec
        rts

; monster curmon, of type tmp6, has just died. If it was the boss it drops what
; its level's 'boss_drops' says: that has been in the level all along, hidden
; like the things in a closed chest (on "level" p_lvl+$80), so there is always
; room for it
boss_dead
        lda tmp6
        cmp #PIC_BOSS / 4 + 1
        bne _r
        lda rd_on
        bne _r
        ldx #0
-       lda o_type,x
        cmp #BOSS_DROP
        bne +
        lda o_lvl,x
        eor #$80
        cmp p_lvl
        beq _drop
+       inx
        cpx #NOBJ
        bne -
_r      rts
_drop   sta o_lvl,x
        ldy curmon
        lda m_x,y
        sta o_x,x
        lda m_y,y
        sta o_y,x
        lda #1
        sta redraw
        lda tmp6
        pha
        lda #7
        sta msgcolor
        jsr mb_clear
        lda #<s_drops
        ldy #>s_drops
        jsr mb_str
        lda #BOSS_DROP
        jsr mb_itemname
        jsr msg_push
        pla
        sta tmp6
        rts
s_drops .null "IT DROPS THE "

; slot X, 1 square away
draw_boss
        stx bs_slot
        ldy #0                  ; which picture: 0, or 1-3 of the attack
        lda s_pic,x
        cmp #PIC_BOSS
        beq +
        iny
        lda atk_t
        cmp #BOSS_T * 2 / 3 + 1
        bcs +
        iny
        cmp #BOSS_T / 3 + 1
        bcs +
        iny
+       lda s_fl,x
        sta th_fl
        stz th_xh               ; left edge
        lda boss_x,y
        bpl +
        dec th_xh
+       clc
        adc s_x,x
        sta th_x
        lda th_xh
        adc #0
        sta th_xh
        lda #112                ; top edge
        sec
        sbc boss_t,y
        clc
        adc s_dy,x
        sta bs_y
        lda boss_w,y
        sta th_w
        lda boss_lo,y
        sta bgp
        lda boss_hi,y
        sta bgp+1
        lda boss_bank,y
        sta RAM_BANK
        lda slot_v,x            ; video memory pages of the four
        ldy #>V_BOSS
        ldx gback
        beq +
        clc
        adc #>V_SPRSET
        ldy #>(V_BOSS + V_BOSSSET)
+       sta bs_v
        tya
        sta bs_v+1
        clc
        adc #8
        sta bs_v+2
        adc #8
        sta bs_v+3
        ldy #0                  ; their attributes
        ldx th_at
_at     lda bs_v,y
        asl a
        asl a
        asl a
        sta sprattr+0,x
        lda bs_v,y
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        ora #$80 | (V_SPR >> 13)
        sta sprattr+1,x
        lda th_x
        clc
        adc bs_dx,y
        sta sprattr+2,x
        lda th_xh
        adc #0
        and #3
        sta sprattr+3,x
        lda bs_y
        clc
        adc bs_dy,y
        sta sprattr+4,x
        stz sprattr+5,x
        lda #$0c
        sta sprattr+6,x
        lda bs_size,y
        sta sprattr+7,x
        txa
        clc
        adc #8
        tax
        iny
        cpy #4
        bne _at
        stx th_at

        stz th_c                ; column by column
_col    lda #1                  ; hidden?
        sta bs_hide
        ldx th_xh
        bne +
        ldx th_x
        cpx #192
        bcs +
        lda boss_wall+1
        cmp zbuf,x
        bcc +
        stz bs_hide
+       ldy #0                  ; A over C, or B over D
        lda th_c
        cmp #64
        bcc +
        iny
+       and #63
        sta VERA_L
        lda bs_v,y
        sta VERA_M
        lda bs_step,y
        sta VERA_H
        phy
        lda #64
        jsr _rec
        ply
        lda th_c
        and #63
        sta VERA_L
        lda bs_v+2,y
        sta VERA_M
        lda #32
        jsr _rec
        inc th_x
        bne +
        inc th_xh
+       inc th_c
        lda th_c
        cmp #96
        bne _col
        lda #MAIN_BANK
        sta RAM_BANK
        rts

; one record into the next A lines of a sprite's column
_rec    sta th_sh
        lda th_c
        cmp th_w
        bcs _blank              ; right of the picture: there is none
        lda (bgp)
        cmp #$ff                ; it is in the next bank
        bne +
        stz bgp
        lda #$a0
        sta bgp+1
        inc RAM_BANK
        lda (bgp)
+       sta th_n
        ldy #1
        lda (bgp),y
        sta th_k
        lda bs_hide
        bne _hide
        lda th_n
        jsr clear_n
        ldy #2
        lda th_fl
        bne _flash
        lda th_k
        jsr bg_copy
_rest   lda th_sh
        sec
        sbc th_n
        sbc th_k
        jsr clear_n
_adv    lda th_k
        clc
        adc #2
        adc bgp
        sta bgp
        bcc +
        inc bgp+1
+       rts
_hide   lda th_sh
        jsr clear_n
        bra _adv
_blank  lda th_sh
        jmp clear_n
_flash  ldx th_k                ; just hit: in white
        beq _rest
        stx bs_n
-       lda (bgp),y
        tax
        lda flashcol,x
        sta VERA_D0
        iny
        dec bs_n
        bne -
        bra _rest

bs_dx   .byte 0, 64, 0, 64
bs_dy   .byte 0, 0, 64, 64
bs_size .byte $f0, $e0, $b0, $a0
bs_step .byte $70 | (V_SPR >> 16), $60 | (V_SPR >> 16)
bs_v    .fill 4, 0
bs_slot .byte 0
bs_y    .byte 0
bs_n    .byte 0
bs_hide .byte 0
        .cerror (V_BOSS & $ff) != 0 || V_BOSS + V_BOSSSET * 2 > V_PSG || (V_BOSS >> 16) != (V_SPR >> 16)

        .else                   ; no boss in art\monsters
boss_level rts
boss_check
        lda s_pic,x
        clc
draw_boss
boss_dead rts
boss_step
        clc
        rts
boss_time
        lda #16
        rts
        .endif
