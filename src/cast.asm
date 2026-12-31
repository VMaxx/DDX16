; ===========================================================================
;  CAST - the 3D view: textured walls, ray cast from the party's square
; ===========================================================================
; As in C:
;   for (c = 0; c < 192; c++) {
;       for (r = ray[c]; !solid(grid[r->square]); r++)
;           if (grid[r->square]) remember(r);       // pit, plate, open door...
;       copy the texture column r->x to tbuf;
;       draw it r->height lines tall;               // one routine per height
;       put the floor and ceiling back above and below, where needed;
;       draw what was remembered, far to near;
;   }
; The rays, textures and drawing routines are made by tools\build_cast.py.
;
; The view is 24x16 tiles in 256 colours, numbered down the columns, so the
; next line of a pixel column is always 8 bytes further on in video memory.

cgp     = $30                   ; the map, while filling the grid
cgs     = $32                   ; start of its row
rp      = $30                   ; the column's ray
bgp     = $32                   ; column of a floor and ceiling picture
scp     = $34                   ; drawing routine
chp     = $36                   ; height of each column in this set
csrc    = $38                   ; texture column: bank and x now in tbuf
ccol    = $40                   ; column
cn      = $41                   ; half height of its wall
cm      = $42                   ; and of what was there before
cq      = $43                   ; number of the drawing routine
cx      = $44                   ; texture column
ctex    = $5b                   ; texture
cnsp    = $5c                   ; pits, plates, ... in front of the wall
crow    = $b3
cset    = $b4                   ; video memory page of the set

cast_view
-       lda gflip               ; the last one is still waiting to be shown
        bne -
        .if TEST                ; how long it takes, in cycles: two bytes to the
        lda $9fb8               ; emulator's log ($9fb8-$9fbb count them)
        sta tcyc
        lda $9fb9
        sta tcyc+1
        lda $9fba
        sta tcyc+2
        .endif
        lda lv_pal              ; its colours: by level and torchlight
        ora dark
        sta pal_new
        jsr cast_grid
        stz anim_on
        lda gl_colh             ; after a glide: colh had other uses, and all of the
        beq _known              ; floor is to be restored, in both sets
        stz gl_colh
        lda #64
        ldx #0
-       sta colh,x
        sta colh + 128,x
        inx
        bne -
_known
        lda #<colh
        sta chp
        lda #>colh
        sta chp+1
        lda gback
        beq +
        lda #<(colh + 192)
        sta chp
        lda #>(colh + 192)
        sta chp+1
        lda #>V_VIEWSET
+       sta cset
        lda #$40                ; step 8: one line down
        sta VERA_H
        stz csrc                ; tbuf is empty
        stz ccol

_col    lda #RAY_BANK
        sta RAM_BANK
        ldx ccol
        lda ray_lo,x
        sta rp
        lda ray_hi,x
        sta rp+1
        stz cnsp
        ldy #0
_walk   lda (rp),y              ; the next square on the ray
        tax
        lda cgrid,x
        bne _some
_pass   iny
        iny
        iny
        bra _walk
_some   bmi _hit
        cmp #5
        beq _open
        ldx cnsp                ; something to draw later
        sta sp_kind,x
        iny
        lda (rp),y              ; where its square starts
        phy
        tay
        lda q_half,y
        sta sp_near,x
        ply
        iny
        iny
        iny
        lda (rp),y              ; and where the next one does
        phy
        tay
        lda q_half,y
        sta sp_far,x
        ply
        dey
        inc cnsp
        bra _walk
_open   iny                     ; open door or gate: where its picture has no
        lda (rp),y              ; opening from top to bottom, it is a wall
        tax
        iny
        lda (rp),y
        cpx #NMIP + 1
        bcs +
        and #31
        tax
        lda open32,x
        bra _o
+       and #63
        tax
        lda open64,x
_o      beq _solid
        ldx cnsp                ; elsewhere: drawn later, over what is behind
        sta sp_kind,x           ; (5)
        lda (rp),y
        sta sp_far,x            ; its column and drawing routine
        dey
        lda (rp),y
        sta sp_near,x
        inc cnsp
        iny
        iny
        bra _walk
_solid  dey
        dey
        lda #$80 + OPEN_TEX
_hit    and #$7f
        sta ctex
        tax
        lda tex_move,x
        tsb anim_on
        iny
        lda (rp),y
        sta cq
        iny
        lda (rp),y
        sta cx

        ldx cq
        lda q_half,x
        sta cn
        ldy ccol
        sta zbuf,y              ; for the sprites (things.asm)
        lda (chp),y
        sta cm
        lda cn
        ldx cnsp
        beq +
        lda #64                 ; the floor gets drawn on: restore it all later
+       sta (chp),y
        lda cm                  ; first line: 64 - the taller of the two
        cmp cn
        bcs +
        lda cn
+       eor #$ff
        sec
        adc #64
        jsr cast_addr
        tya                     ; column of the background: 128 bytes each
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc #BG_BANK
        sta bgbank
        lda cm
        cmp cn
        beq _wall
        bcc _wall
        jsr bg_col
        lda #64                 ; ceiling, where the old wall was taller
        sec
        sbc cm
        tay
        lda cm
        sec
        sbc cn
        jsr bg_copy

_wall   ldx cq
        beq _below              ; nothing but darkness
        ldy ctex
        cpy #$7f
        bne +
        lda cn                  ; the end of the light: a black wall
        asl a
        jsr clear_n             ; (things.asm)
        bra _below
+
        jsr tex_col
        jsr tex_draw

_below  lda cm
        sec
        sbc cn
        beq _over
        bcc _over
        pha
        jsr bg_col
        lda #64
        clc
        adc cn
        tay
        pla
        jsr bg_copy

_over   dec cnsp                ; the squares passed, far to near
        bmi _next
        ldx cnsp
        lda sp_kind,x
        cmp #5
        bcs _arch
        tay                     ; pit, plate or teleporter: its strip of the
        cpy #3                  ; floor picture that has one on every square
        bcc +
        sta anim_on
+       lda _alt_c-1,y          ; column 192 * (kind - 1) + ccol, 128 to a bank
        clc
        adc ccol
        sta crow
        lda #0
        rol a
        asl crow
        rol a
        adc _alt_b-1,y          ; (C = 0)
        sta RAM_BANK
        lsr crow
        ldy crow                ; the column in its bank
        lda sp_near,x
        sec
        sbc sp_far,x
        beq _over
        pha
        tya                     ; 64 bytes a column
        lsr a
        ror bgp
        lsr a
        ror bgp
        ora #$a0
        sta bgp+1
        lda bgp
        and #$c0
        sta bgp
        lda sp_far,x
        pha
        clc
        adc #64
        jsr cast_addr
        ply
        pla
        jsr bg_copy
        bra _over
_alt_c  .byte 0, 64, 128, 192
_alt_b  .byte ALT_BANK, ALT_BANK + 1, ALT_BANK + 2, ALT_BANK + 3
_arch   lda sp_near,x           ; open door or gate: on top of what is behind it
        sta cq
        lda sp_far,x
        sta cx
        jsr cast_arch
        jmp _over

_next   inc ccol
        lda ccol
        cmp #192
        beq +
        jmp _col
+       lda #MAIN_BANK
        sta RAM_BANK
        rts

; an open door in column ccol: cq = drawing routine, cx = its column
cast_arch
        lda #OPEN_TEX
        sta ctex
        ldy cq
        lda #64
        sec
        sbc q_half,y
        jsr cast_addr
        ldx cq
        ldy ctex
        lda cx                  ; (glide.asm: bit 7 for tex_half)
        bpl +
        and #$7f
        sta cx
        jsr tex_half
        bra ++
+       jsr tex_col
+       php                     ; VERA leaves out the bytes that are 0: the opening
        sei                     ; (not for what the interrupt writes)
        lda #4
        sta VERA_CTRL
        lda #$80
        sta FX_CTRL
        stz VERA_CTRL
        jsr tex_draw
        lda #4
        sta VERA_CTRL
        stz FX_CTRL
        stz VERA_CTRL
        plp
        rts

; X = drawing routine, Y = texture, cx = its column: gets that into tbuf
tex_col
        cpx #NMIP + 1
        bcs _full
        tya                     ; far: 32 pixel textures, two in a bank
        lsr a
        tay
        lda cx
        bcc +
        ora #$80
+       tax
        tya
        clc
        adc #MIP_BANK
        cmp csrc
        bne _load
        cpx csrc+1
        beq _have
_load   sta csrc
        stx csrc+1
        and #$7f
        sta RAM_BANK
        .for r := 0, r < 32, r += 1
        lda $a000 + r * 256,x
        sta TBUF + r
        .next
        rts
_full   tya
        clc
        adc #TEX_BANK
        ldx cx
        cmp csrc
        bne +
        cpx csrc+1
        beq _have
+       sta csrc
        stx csrc+1
        sta RAM_BANK
        .for r := 0, r < 64, r += 1
        lda $a000 + r * 128,x
        sta TBUF + r
        .next
_have   rts

; the same with every other line of a big texture, for a routine for small ones
; (they are 128 bytes apart, the lines of the small textures 256)
tex_half
        tya
        clc
        adc #TEX_BANK + $80
        ldx cx
        cmp csrc
        bne tex_col._load
        cpx csrc+1
        bne tex_col._load
        rts

tex_draw                        ; and draws it
        ldx cq
        lda q_bank,x
        sta RAM_BANK
        lda q_lo,x
        sta scp
        lda q_hi,x
        sta scp+1
        jmp (scp)

; A = line of the view: VERA address of column ccol there; Y = ccol
cast_addr
        ldy ccol
        sta crow
        and #31                 ; line * 8 + column & 7
        asl a
        asl a
        asl a
        sta VERA_L
        tya
        and #7
        ora VERA_L
        sta VERA_L
        lda crow
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        sta crow
        tya                     ; + column / 8 * 1024
        lsr a
        and #$7c
        clc
        adc crow
        adc cset
        sta VERA_M
        rts

bg_col  lda bgbank              ; bgp = column ccol of the background
        sta RAM_BANK
        lda ccol
        and #$3f
        lsr a
        ora #$a0
        sta bgp+1
        lda #0
        ror a
        sta bgp
        rts

bg_copy asl a                   ; A (0-64) bytes from (bgp),y on
        tax
        jmp (_tab,x)
_tab    .for n := 0, n <= 64, n += 1
        .word _end - n * 6
        .next
        .for n := 0, n < 64, n += 1
        lda (bgp),y
        sta VERA_D0
        iny
        .next
_end    rts

; cgrid = what is on each square the rays can reach (cg_kind), row by row
cast_grid
        ldy fy                  ; one step ahead and one to the right on the map
        ldx fx
        jsr cast_delta
        sta cgf
        stx cgf+1
        ldy ry
        ldx rx
        jsr cast_delta
        sta cgr
        stx cgr+1
        ldx p_x
        ldy p_y
        jsr cellat
        lda cp
        sta cgs
        lda cp+1
        sta cgs+1
        stz cgi
        stz cgd
_row    ldx cgd                 ; from the party's column to the left end
        cpx light               ; beyond the light: darkness
        beq +
        bcc +
        ldx cgi
        lda #$ff
-       sta cgrid,x
        inx
        cpx #GEND
        bne -
        bra _end
+
        lda cg_wide,x
        sta cgn
        tax
        lda cgs
        sta cgp
        lda cgs+1
        sta cgp+1
-       lda cgp
        sec
        sbc cgr
        sta cgp
        lda cgp+1
        sbc cgr+1
        sta cgp+1
        dex
        bne -
        asl cgn
        inc cgn
        ldx cgi
_sq     lda (cgp)               ; (squares off the map are behind its walls:
        jsr cell_kind           ; whatever is read there is never looked at)
        sta cgrid,x
        inx
        lda cgp
        clc
        adc cgr
        sta cgp
        lda cgp+1
        adc cgr+1
        sta cgp+1
        dec cgn
        bne _sq
        stx cgi
        lda cgs
        clc
        adc cgf
        sta cgs
        lda cgs+1
        adc cgf+1
        sta cgs+1
        inc cgd
        lda cgd
        cmp #CGDEPTH
        bne _row
_end    lda #$ff                ; the end of a ray
        sta cgrid+GEND
        rts

; A = byte of the map: what the view makes of it, see KIND in build_cast.py (X is kept)
cell_kind
        tay
        and #$0f
        cmp #T_LOCKED
        beq _lock
        cmp #T_SWITCH
        beq _lever
        ora anim                ; 16 every other half second
        tay
        lda cg_kind,y
        rts
_lock   tya                     ; the lock has its key's colour
        lsr a
        lsr a
        lsr a
        lsr a
        and #3
        clc
        adc #$81
        rts
_lever  tya
        and #F_UP
        beq +
        lda #$8c                ; the lever is up
        rts
+       lda #$88
        rts

cast_delta
        tya                     ; XA = Y * 32 + X, for steps of -1, 0, 1
        bmi _up
        beq _flat
        lda #32
        ldx #0
        rts
_up     lda #<(-32)
        ldx #$ff
        rts
_flat   txa
        ldx #0
        cmp #0
        bpl +
        dex
+       rts

; the palette for pal_new: from the interrupt, with the new view
cast_pal
        lda pal_new
        cmp pal_now
        beq _same
        sta pal_now
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc #PAL_BANK
        sta RAM_BANK
        lda pal_now
        and #15
        asl a
        ora #$a0
        sta _p+2
        #vaddr V_PAL
        ldy #2
        ldx #0
_p      lda $a000,x
        sta VERA_D0
        inx
        bne _p
        inc _p+2
        dey
        bne _p
        lda #MAIN_BANK
        sta RAM_BANK
_same   rts
pal_new .byte 0
anim    .byte 0                 ; 0 or 16 (game_loop): which pictures of what moves
anim_on .byte 0                 ; not 0: something that moves is in view
pal_now .byte $ff

; the tile maps of both sets, and no walls yet: once, from video_init
cast_init
        lda #$ff
        sta pal_now
        jsr cast_pal
        ldx #0
        lda #64
-       sta colh,x
        sta colh + 128,x
        inx
        bne -
        stz cset                ; 0, then 1
_set    lda #0                  ; first tile of the row
        sta crow
_row    stz VERA_L
        lda crow                ; map line * 128
        lsr a
        ldx cset
        ora vmap_hi,x
        sta VERA_M
        lda #0
        ror a
        sta VERA_L
        lda #VSTEP1
        sta VERA_H
        lda crow                ; tile = set * 384 + column * 16 + row
        ldy #0
        ldx cset
        beq +
        ora #$80
        iny
+       ldx #24
-       sta VERA_D0
        sty VERA_D0
        clc
        adc #16
        bcc +
        iny
+       dex
        bne -
        inc crow
        lda crow
        cmp #16
        bne _row
        inc cset
        lda cset
        cmp #2
        bne _set
        rts
