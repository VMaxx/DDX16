; ===========================================================================
;  RENDER - first-person view, minimap, monster sprites
; ===========================================================================

render
        lda #0
        sta redraw
        jsr gl_step             ; on the way there? (glide.asm)
        lda gl_new              ; (for all pictures of a move the same)
        bne +
        jsr build_view
        jsr mark_explored
+       lda gl_p
        beq +
        jsr gl_view
        bra ++
+       jsr cast_view
+       lda mmforce
        bne +
        lda p_x
        cmp mm_lx
        bne +
        lda p_y
        cmp mm_ly
        bne +
        lda p_dir
        cmp mm_ld
        bne +
        lda p_lvl
        cmp mm_ll
        beq ++
+       jsr draw_minimap
+       lda gl_p
        beq +
        jsr gl_things           ; monsters and items on the way
        lda #1                  ; and the next picture is due
        sta redraw
        jmp gfx_commit
+       jsr draw_things         ; monsters and items (things.asm)
        jmp gfx_commit          ; hand it all to VERA (x16.asm)

; cellat: X=x Y=y on current level -> A = cell byte, cp -> cell, Y = 0
; (out of range returns T_WALL and leaves cp unchanged)
cellat
        cpx #32
        bcs _out
        cpy #32
        bcs _out
        txa
        clc
        adc ylo,y
        sta cp
        lda yhi,y
        adc levbase
        sta cp+1
        ldy #0
        lda (cp),y
        rts
_out    ldy #0
        lda #T_WALL
        rts

setcell ldy #0
        sta (cp),y
        lda #1
        sta mmforce
        rts

; direction vectors from p_dir: fx,fy forward, rx,ry right
dir_vectors
        ldx p_dir
        lda dir_dx,x
        sta fx
        lda dir_dy,x
        sta fy
        inx
        txa
        and #3
        tax
        lda dir_dx,x
        sta rx
        lda dir_dy,x
        sta ry
        rts

; build the 11x4 grid of cells in front of the party
build_view
        jsr dir_vectors
        lda rx
        asl
        asl
        clc
        adc rx
        sta tmp0
        lda p_x
        sec
        sbc tmp0
        sta bx
        lda ry
        asl
        asl
        clc
        adc ry
        sta tmp0
        lda p_y
        sec
        sbc tmp0
        sta by
        lda #0
        sta vgi
        lda #4
        sta tmp4
_d      lda bx
        sta vx
        lda by
        sta vy
        lda #11
        sta tmp5
_i      ldx vx
        ldy vy
        jsr cellat
        ldx vgi
        sta vg,x
        inc vgi
        lda vx
        clc
        adc rx
        sta vx
        lda vy
        clc
        adc ry
        sta vy
        dec tmp5
        bne _i
        lda bx
        clc
        adc fx
        sta bx
        lda by
        clc
        adc fy
        sta by
        dec tmp4
        bne _d
        rts

; mark the cells the party can see as explored (for the map)
mark_explored
        lda rx
        asl
        sta tmp0
        lda p_x
        sec
        sbc tmp0
        sta bx
        lda ry
        asl
        sta tmp0
        lda p_y
        sec
        sbc tmp0
        sta by
        ldx light
        inx
        stx tmp4
_d      lda bx
        sta vx
        lda by
        sta vy
        lda #5
        sta tmp5
_i      ldx vx
        ldy vy
        cpx #32
        bcs +
        cpy #32
        bcs +
        jsr seeable             ; only cells that can be seen get explored
        beq +
        ldx vx
        ldy vy
        jsr cellat
        ora #F_EXPL
        sta (cp),y
+       lda vx
        clc
        adc rx
        sta vx
        lda vy
        clc
        adc ry
        sta vy
        dec tmp5
        bne _i
        lda bx
        clc
        adc fx
        sta bx
        lda by
        clc
        adc fy
        sta by
        dec tmp4
        bne _d
        rts

; ---------------------------------------------------------------------------
; 16x16 auto-map to the right of the view, party in the centre
draw_minimap
        lda #0
        sta mmforce
        lda p_x
        sta mm_lx
        lda p_y
        sta mm_ly
        lda p_dir
        sta mm_ld
        lda p_lvl
        sta mm_ll
        lda #0
        sta tmp4                ; screen row
        sta tmp2                ; cell number
        inc mm_dirty
_r
        lda p_y
        clc
        adc tmp4
        sec
        sbc #8
        sta vy                  ; map row
        cmp #32
        bcs +
        tay
        lda ylo,y
        sta ptr1
        lda yhi,y
        clc
        adc levbase
        sta ptr1+1
+       lda p_x
        sec
        sbc #8
        sta vx
        lda #0
        sta tmp5                ; screen column
_c      stz curcolor
        lda #VT_BLANK - VT_MM   ; unknown
        ldx vy
        cpx #32
        bcs _have
        ldy vx
        cpy #32
        bcs _have0
        lda (ptr1),y
        bpl _have0
        and #$0f
        tax
        lda mm_color,x
        sta curcolor
        lda mm_type_tile,x
        jmp _have
_have0  lda #VT_BLANK - VT_MM
_have   ldx tmp5
        cpx #8
        bne +
        ldx tmp4
        cpx #8
        bne +
        lda #1
        sta curcolor
        lda p_dir
        clc
        adc #12
+       ldx tmp2                ; tile and colour, for gfx_commit
        sta MMTILE,x
        lda curcolor
        sta MMCOL,x
        inc tmp2
        inc vx
        inc tmp5
        lda tmp5
        cmp #16
        bne _c
        inc tmp4
        lda tmp4
        cmp #16
        beq +
        jmp _r
+       ldx #3                  ; monsters attacking from next to the party: a red dot
-       lda ma_bit,x
        and ma_mask
        beq +
        ldy _side,x
        lda #0                  ; (tile 0 has its own colour)
        sta MMTILE,y
        sta MMCOL,y
+       dex
        bpl -
        rts
_side   .byte 7 * 16 + 8, 8 * 16 + 9, 9 * 16 + 8, 8 * 16 + 7    ; north, east, south, west

; Those dots. ma_t = how long each of the four has left: an attack sets it to a bit more
; than the time to that monster's next one. In C:
;   for (new = 0, d = 3; d >= 0; d--)
;       if (ma_t[d]) { ma_t[d]--; if (monster next to the party on side d) new |= bit[d]; }
;   if (new != ma_mask) { ma_mask = new; draw the map again; }
ma_t    .fill 4, 0              ; north, east, south, west
ma_mask .byte 0                 ; the dots to draw, a bit each
ma_new  .byte 0
ma_x    .byte 0                 ; where the party was
ma_y    .byte 0
ma_bit  .byte 1, 2, 4, 8

mark_attackers                  ; every tick
        lda p_x                 ; the party has moved: out of their reach
        cmp ma_x
        bne +
        lda p_y
        cmp ma_y
        beq ++
+       jsr ma_clear
+       stz ma_new
        ldx #3
-       lda ma_t,x
        beq +
        dec ma_t,x
        lda p_x
        clc
        adc dir_dx,x
        sta tx
        lda p_y
        clc
        adc dir_dy,x
        sta ty
        phx
        jsr mon_at
        plx
        bcc +                   ; dead or gone
        lda ma_bit,x
        tsb ma_new
+       dex
        bpl -
        lda ma_new
        cmp ma_mask
        beq +
        sta ma_mask
        lda #1
        sta mmforce
        sta redraw
+       rts

ma_clear
        ldx #3
-       stz ma_t,x
        dex
        bpl -
        lda p_x
        sta ma_x
        lda p_y
        sta ma_y
        rts

; monster curmon attacks: mark the side it is on
mark_attack
        ldx curmon
        ldy #3
-       lda p_x
        clc
        adc dir_dx,y
        cmp m_x,x
        bne +
        lda p_y
        clc
        adc dir_dy,y
        cmp m_y,x
        beq _is
+       dey
        bpl -
        rts
_is     lda m_timer,x           ; until it attacks again
        clc
        adc #10
        sta ma_t,y
        rts
