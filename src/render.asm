; ===========================================================================
;  RENDER - first-person view, minimap, monster sprites
; ===========================================================================

render
        lda #0
        sta redraw
        jsr build_view
        jsr mark_explored
        jsr cast_view
        lda mmforce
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
_c      lda #0                  ; unknown
        sta curcolor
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
_have0  lda #0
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
+       rts
