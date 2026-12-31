; ===========================================================================
;  GLIDE, the part in bank 2: rays, floor and ceiling (see glide.asm)
; ===========================================================================
; The tables (gt_*) come from tools\build_glide.py.

; ---------------------------------------------------------------------------
; the rays: which wall each of the 96 sees. As in C:
;   nr = distance to the next border sideways, nf = forwards;
;   for (;;) {
;       if (nr < nf) { square += sr; z = nr; nr += dr; } else { square += sf; z = nf; nf += df; }
;       if (gg[square]) break;                      // open doors: remember, and go on
;   }
;   column of the texture = place + z * direction, routine by z;
gl_rays ldx gl_ang
        lda gt_ar_lo,x
        sta g_ar
        lda gt_ar_hi,x
        sta g_ar+1
        lda gt_af_lo,x
        sta g_af
        lda gt_af_hi,x
        sta g_af+1
        lda gt_br_lo,x
        sta _br1+1
        lda gt_br_hi,x
        sta _br2+1
        lda gt_bf_lo,x
        sta _bf1+1
        lda gt_bf_hi,x
        sta _bf2+1
        stz g_i
        stz g_j
        lda #$e6                ; inc g_j
        sta _dirn
        lda gl_ang
        sec
        sbc #6
        bcs +
        eor #$ff                ; to the left: the mirror image
        inc a
        ldx #95
        stx g_j
        ldx #$c6                ; dec g_j
        stx _dirn
+       tax                     ; the tables of this angle, 96 bytes each
        lda gt_at_lo,x
        clc
        adc #<gt_d
        sta _d1+1
        lda gt_at_hi,x
        adc #>gt_d
        sta _d1+2
        lda _d1+1
        clc
        adc #96
        sta _d2+1
        lda _d1+2
        adc #0
        sta _d2+2
        lda _d2+1
        clc
        adc #96
        sta _d3+1
        lda _d2+2
        adc #0
        sta _d3+2
        lda _d3+1
        clc
        adc #96
        sta _d4+1
        lda _d3+2
        adc #0
        sta _d4+2
        lda gl_ang
        eor #6
        sta g_n                 ; 0: a step
        bne _ray
        stz g_df                ; straight ahead every square is 1 long,
        lda #1
        sta g_df+1
        lda #16
        sta g_sf
        lda #4                  ; and VERA multiplies: the products go to V_MUL one
        sta VERA_CTRL           ; after the other, and are read back through the other port
        lda #$40
        sta FX_CTRL
        lda #$90
        sta FX_MULT
        lda #1
        sta VERA_CTRL
        stz VERA_L
        lda #>V_MUL
        sta VERA_M
        lda #$10 | (V_MUL >> 16)
        sta VERA_H
        stz VERA_CTRL
        stz VERA_L
        lda #>V_MUL
        sta VERA_M
        lda #$30 | (V_MUL >> 16)
        sta VERA_H
        lda #12
        sta VERA_CTRL
        stz FX_CACHE+3

_ray    ldy g_j
_d1     lda gt_d,y
        sta g_dr
_d2     lda gt_d,y
        sta g_dr+1
        ldx #1
        lda gl_frp
        bit g_ar+1
        bpl +
        ldx #$ff
        lda gl_frm
+       stx g_sr
        ldx g_n
        bne _angle
        sta FX_CACHE+2          ; nr = dr * fraction
        lda g_dr
        sta FX_CACHE
        lda g_dr+1
        sta FX_CACHE+1
        stz VERA_D0
        lda VERA_D1
        lda VERA_D1
        sta g_nr
        lda VERA_D1
        sta g_nr+1
        lda VERA_D1
        lda gl_nf0
        sta g_nf
        stz g_nf+1
        bra _go
_angle  lda g_dr+1              ; turns: from the middle of the square
        lsr a
        sta g_nr+1
        lda g_dr
        ror a
        sta g_nr
_d3     lda gt_d,y
        sta g_df
_d4     lda gt_d,y
        sta g_df+1
        lsr a
        sta g_nf+1
        lda g_df
        ror a
        sta g_nf
        lda #16
        bit g_af+1
        bpl +
        lda #256 - 16
+       sta g_sf
_go     ldx g_i
        stz gd_q,x
        ldx gl_own0

_walk   lda g_nr
        cmp g_nf
        lda g_nr+1
        sbc g_nf+1
        bcs _ahead
        txa                     ; sideways
        clc
        adc g_sr
        tax
        lda gg,x
        bne _hits
_side   lda g_nr
        clc
        adc g_dr
        sta g_nr
        lda g_nr+1
        adc g_dr+1
        sta g_nr+1
        bra _walk
_ahead  txa
        clc
        adc g_sf
        tax
        lda gg,x
        bne _hitf
_front  lda g_nf
        clc
        adc g_df
        sta g_nf
        lda g_nf+1
        adc g_df+1
        sta g_nf+1
        bra _walk

_hits   phx
        pha
        lda g_nr
        sta g_z
        lda g_nr+1
        sta g_z+1
        lda g_af
        sta g_m
        lda g_af+1
        sta g_m+1
        lda gl_f0
        sta g_u
        lda g_ar+1              ; seen from the right, the picture runs the other way
        eor #$80
        sta g_fl
        lda #1
        sta g_sd
        jsr gl_texel
        pla
        plx
        cmp #5
        bne _wall
        jsr gl_door
        bcc _side
        bra _shut
_hitf   phx
        pha
        lda g_nf
        sta g_z
        lda g_nf+1
        sta g_z+1
        lda g_ar
        sta g_m
        lda g_ar+1
        sta g_m+1
        lda gl_r0
        sta g_u
        lda g_af+1
        sta g_fl
        stz g_sd
        jsr gl_texel
        pla
        plx
        cmp #5
        bne _wall
        jsr gl_door
        bcc _front
_shut   lda #OPEN_TEX
_wall   and #$7f
        cmp #$7f
        beq +
        ora g_h1
+       ldx g_i
        sta gr_t,x
        lda g_j1
        sta gr_q,x
        lda g_x1
        sta gr_x,x

        lda g_ar                ; the next ray
        clc
_br1    adc #0
        sta g_ar
        lda g_ar+1
_br2    adc #0
        sta g_ar+1
        lda g_af
        clc
_bf1    adc #0
        sta g_af
        lda g_af+1
_bf2    adc #0
        sta g_af+1
_dirn   inc g_j                 ; (or dec)
        inc g_i
        lda g_i
        cmp #96
        beq +
        jmp _ray
+       lda #4
        sta VERA_CTRL
        stz FX_CTRL
        stz FX_MULT
        stz VERA_CTRL
        rts
g_j1    .byte 0                 ; from gl_texel: drawing routine
g_x1    .byte 0                 ; and column of the texture
g_h1    .byte 0                 ; $40: every other line of it

; a wall at distance g_z: which column, how high, how dark
gl_texel
        lda g_m                 ; |direction| * 128
        asl a
        lda g_m+1
        rol a
        bcc +
        eor #$ff
+       sta g_t                 ; * distance, only the fraction (gt_sq: quarter squares)
        clc
        adc g_z
        tay
        lda gt_sq,y
        bcc +
        lda gt_sq+256,y
+       sta g_x1
        lda g_t
        sec
        sbc g_z
        bcs +
        eor #$ff
        inc a
+       tay
        lda g_x1
        sec
        sbc gt_sq,y
        ldx g_z+1
        beq _u
        asl g_t                 ; and * the whole squares
-       clc
        adc g_t
        dex
        bne -
_u      bit g_m+1
        bmi +
        clc
        adc g_u
        bra ++
+       eor #$ff
        sec
        adc g_u
+       bit g_fl
        bpl +
        eor #$ff
+       eor #$80                ; from the edge, not the middle
        sta _uu

        lda g_z                 ; shade: by distance, sides a little darker
        cmp #$80
        lda g_z+1
        sbc #0
        bpl +
        lda #0
+       clc
        adc g_sd
        cmp #6
        bcc +
        lda #5
+       tax
        lda g_z+1
        bne _far
        ldy g_z
        lda gt_q0,y
        bra _near
_far    cmp #4
        ldy #255 - 64
        bcs +
        lsr a
        sta g_t
        lda g_z
        ror a
        lsr g_t
        ror a
        sec
        sbc #64
        tay
+       lda gt_q1,y
        cpx #2
        bcs _dim
_near   sta g_j1
        stz g_h1
        cmp #NMIP + 1
        bcs +
        lda #$40                ; bright, but not high (tex_half)
        sta g_h1
+       lda _uu
        lsr a
        lsr a
        cpx #0
        beq +
        ora #$40
+       sta g_x1
        rts
_dim    sta g_j1
        stz g_h1
        lda _uu
        lsr a
        lsr a
        lsr a
        ora _sh-2,x
        sta g_x1
        rts
_sh     .byte 0, 32, 64, 96
_uu     .byte 0

; an open door on the ray: C = 1 if its picture is all wall here
gl_door lda g_x1
        ldy g_h1
        bne +
        ldy g_j1
        cpy #NMIP + 1
        bcs +
        and #31
        tay
        lda open32,y
        bra ++
+       and #63
        tay
        lda open64,y
+       cmp #1
        bcc _shut
        lda g_z+1               ; the party is going through: out of sight
        bne +
        lda g_z
        cmp #77
        bcc _r
+       ldy g_i
        lda gd_q,y              ; (only the first one)
        bne +
        lda g_j1
        sta gd_q,y
        lda g_h1
        asl a
        ora g_x1                ; (bit 7: tex_half)
        sta gd_x,y
+       clc
_r      rts
_shut   sec
        rts

; ---------------------------------------------------------------------------
; floor and ceiling, two lines at a time, only the tiles (8 columns) from the first to the last
; that show any. VERA follows the way over the floor by itself: each read of VERA_D1 gives the
; next dot of the map V_FMAP, 4 reads fill its cache, and a write to VERA_D0 stores all 4
gf_a    = g_nr                  ; the first tile
gf_b    = g_nr+1                ; and the last
gf_j    = g_nf                  ; pair of lines, from the horizon
gf_n    = g_nf+1
gf_x    = g_dr                  ; the way from column to column, * 512
gf_v    = g_df
gf_px   = g_ar                  ; where it starts, * 256
gf_pv   = g_af
gf_m    = g_z
gf_l    = g_sr

gl_floor
        jsr gl_marks
        ldx #0                  ; the lowest wall in each tile
        ldy #0
_min    lda #64
        sta g_t
        lda #4
        sta g_n
-       phx
        lda gr_q,x
        tax
        lda q_half,x
        plx
        cmp g_t
        bcs +
        sta g_t
+       inx
        dec g_n
        bne -
        lda g_t
        sta gh_min,y
        iny
        cpy #24
        bne _min

        ldx gl_ang              ; its row of the tables
        txa
        sec
        sbc #6
        bcs +
        eor #$ff
        inc a
+       tax
        lda _rows,x
        sta gl_row
        stz gf_a
        lda #23
        sta gf_b
        lda #30                 ; first 4 lines at a time
        sta gf_j
        lda #$40                ; step 8: one line down
        sta VERA_H
        lda #4
        sta VERA_CTRL
        lda #$63                ; cache writes, cache fill, affine
        sta FX_CTRL
        stz FX_MULT
        lda #$1e000 >> 9
        sta FX_TILEBASE

_row    lda gf_j                ; which tiles show it
        cmp #GT_BIG
        ror gl_big
        bpl +
        inc a
+       inc a
        asl a
        ldx gf_a
-       cmp gh_min,x
        beq +
        bcs ++
+       inx
        cpx #24
        bne -
        jmp _done               ; none, and none further up
+       stx gf_a
        ldx gf_b
-       cmp gh_min,x
        beq +
        bcs ++
+       dex
        bra -
+       stx gf_b
        txa
        sec
        sbc gf_a
        inc a
        sta gf_n
        ldx gf_j
        cpx #GT_ROW0
        bcc _flat
        cpx #10                 ; the second shade
        bne +
        lda #4
        sta VERA_CTRL
        lda #V_FMAP >> 9
        sta FX_TILEBASE
+
        txa
        clc
        adc gl_row
        tay
        lda gt_ex_lo - GT_ROW0,y
        sta gf_x
        lda gt_ex_hi - GT_ROW0,y
        sta gf_x+1
        lda gt_ev_lo - GT_ROW0,y
        sta gf_v
        lda gt_ev_hi - GT_ROW0,y
        sta gf_v+1
        lda gl_ang
        cmp #6
        bcs +
        lda #0                  ; to the left
        sec
        sbc gf_v
        sta gf_v
        lda #0
        sbc gf_v+1
        sta gf_v+1
+       jsr gl_start
        lda #6                  ; DCSEL 3
        sta VERA_CTRL
        lda gf_x
        sta FX_XINC_L
        lda gf_x+1
        sta FX_XINC_H
        lda gf_v
        sta FX_YINC_L
        lda gf_v+1
        and #$7f
        sta FX_YINC_H
        lda #(V_FMAP >> 9) | 2  ; the floor
        jsr _at
        lda gf_j
        asl a
        ora #64
        jsr _addr
        jsr gl_tiles
        lda #((V_FMAP + GT_CMAP * 64) >> 9) | 1    ; the ceiling, upside down
        jsr _at
        lda gl_big
        asl a                   ; (C = 1: 2 lines more)
        lda #31
        bcc +
        dec a
+       sec
        sbc gf_j
        asl a
        jsr _addr
        jsr gl_tiles
        lda gf_j
        cmp #GT_BIG + 1
        bcc _up
        dec gf_j
_up     dec gf_j
        lda gf_j
        cmp #2
        bcs _row2
_done   lda #4
        sta VERA_CTRL
        stz FX_CTRL
        stz VERA_CTRL
        rts
_row2   jmp _row

_flat   lda #4                  ; far away: one colour
        sta VERA_CTRL
        lda #$40
        sta FX_CTRL
        lda gt_flat,x
        jsr _fill
        lda gf_j
        asl a
        ora #64
        jsr _addr
        jsr gl_plain
        ldx gf_j
        lda gt_ceil,x
        jsr _fill
        lda #31
        sec
        sbc gf_j
        asl a
        jsr _addr
        jsr gl_plain
        bra _up
_fill   ldy #12
        sty VERA_CTRL
        sta FX_CACHE
        sta FX_CACHE+1
        sta FX_CACHE+2
        sta FX_CACHE+3
        rts
_at     ldy #4                  ; map A, from gf_px, gf_pv
        sty VERA_CTRL
        sta FX_MAPBASE
        lda #10
        sta VERA_CTRL
        lda gf_px
        sta FX_XPOS_S
        lda gf_pv
        sta FX_YPOS_S
        lda #8
        sta VERA_CTRL
        lda gf_px+1
        sta FX_XPOS_L
        stz FX_XPOS_H
        lda gf_pv+1
        sta FX_YPOS_L
        stz FX_YPOS_H
        rts
_addr   tay                     ; line A, tile gf_a: X = low byte of its address,
        and #31                 ; Y that of the right half, A the next one
        asl a
        asl a
        asl a
        tax
        tya
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        sta gf_m
        lda gf_a
        asl a
        asl a
        clc
        adc gf_m
        adc cset
        pha
        txa
        ora #4
        tay
        lda gf_n
        sta gf_l
        pla
        clc
        rts
_rows   .byte range(7) * GT_ROWS
gl_row  .byte 0

; where tile gf_a of this line is on the map: from the middle (tile 12)
;   gf_px = (r0 + 1/2) * 32 + 4 * ((gf_a - 12) * gf_x + 8 * gf_v)
;   gf_pv = -(f0 + 1/2) * 32 + 4 * ((gf_a - 12) * gf_v - 8 * gf_x)
gl_start
        lda gf_x
        sta g_a
        lda gf_x+1
        sta g_a+1
        jsr _times
        lda gf_v
        sta g_a
        lda gf_v+1
        sta g_a+1
        jsr _by8
        lda g_m
        clc
        adc g_a
        sta g_m
        lda g_m+1
        adc g_a+1
        asl g_m
        rol a
        asl g_m
        rol a
        sta g_m+1
        lda gl_r0
        sta g_a
        lda gl_r0+1
        jsr _by32
        lda g_a
        clc
        adc g_m
        sta gf_px
        lda g_a+1
        adc g_m+1
        clc
        adc #16
        sta gf_px+1

        lda gf_v
        sta g_a
        lda gf_v+1
        sta g_a+1
        jsr _times
        lda gf_x
        sta g_a
        lda gf_x+1
        sta g_a+1
        jsr _by8
        lda g_m
        sec
        sbc g_a
        sta g_m
        lda g_m+1
        sbc g_a+1
        asl g_m
        rol a
        asl g_m
        rol a
        sta g_m+1
        lda gl_f0
        sta g_a
        lda gl_f0+1
        jsr _by32
        lda g_m
        sec
        sbc g_a
        sta gf_pv
        lda g_m+1
        sbc g_a+1
        sec
        sbc #16
        sta gf_pv+1
        rts
_by32   asl g_a                 ; (high byte in A)
        rol a
        asl g_a
        rol a
        bra _b8
_by8    lda g_a+1
_b8     asl g_a
        rol a
        asl g_a
        rol a
        asl g_a
        rol a
        sta g_a+1
        rts
_times  stz g_m                 ; g_m = g_a * (gf_a - 12)
        stz g_m+1
        lda gf_a
        sec
        sbc #12
        beq _r
        tax
        bpl +
        eor #$ff
        inc a
+
_bit    lsr a
        bcc +
        pha
        lda g_m
        clc
        adc g_a
        sta g_m
        lda g_m+1
        adc g_a+1
        sta g_m+1
        pla
+       asl g_a
        rol g_a+1
        cmp #0
        bne _bit
        txa
        bpl _r
        lda #0
        sec
        sbc g_m
        sta g_m
        lda #0
        sbc g_m+1
        sta g_m+1
_r      rts

; the floor's map: plain where the last picture had something, then what gg has
gl_marks
        ldy gl_nm
        beq +
-       lda gl_mi-1,y
        ldx #0
        jsr gl_mark
        dey
        bne -
+       sty gl_nm
_new    cpy gs_n
        beq _r
        ldx gl_ang              ; the map is 8 squares wide: only what is in reach
        lda #4                  ; (r -4 to 3, to the left -5 to 2, to the right -2 to 5)
        cpx #6
        beq +
        lda #3
        bcc +
        lda #6
+       sta g_t
        lda gs_i,y
        and #15
        sec
        sbc g_t
        cmp #8
        bcs _next
        lda gs_i,y              ; (f -3 to 4)
        sec
        sbc #4 * 16
        bmi _next
        lda gs_k,y              ; 1 pit, 2 plate, 3 or 4 teleporter
        cmp #4
        bne +
        dec a
+       asl a
        asl a
        asl a
        asl a
        tax
        lda gs_i,y
        jsr gl_mark
        phy
        ldy gl_nm
        sta gl_mi,y
        inc gl_nm
        ply
_next   iny
        bra _new
_r      rts
gl_nm   .byte 0
gl_mi   .fill 8, 0

; square A of the map gets the 16 tiles gt_tile + X. Keeps A and Y
gl_mark pha
        phy
        pha
        lsr a
        lsr a
        lsr a
        lsr a
        eor #$ff                ; row (6 - it) & 7: 128 bytes each
        clc
        adc #7
        and #7
        lsr a
        ora #>V_FMAP
        sta VERA_M
        lda #0
        ror a
        sta g_t
        pla
        and #7
        asl a
        asl a
        ora g_t
        sta g_t
        lda #VSTEP1
        sta VERA_H
        lda #4
        sta g_n
-       lda g_t
        sta VERA_L
        ldy #4
-       lda gt_tile,x
        sta VERA_D0
        inx
        dey
        bne -
        lda g_t
        clc
        adc #32
        sta g_t
        dec g_n
        bne --
        ply
        pla
        rts

gl_big  .byte 0                 ; bit 7: 4 lines at a time

; gf_l tiles, two lines or four
gl_tiles
        bit gl_big
        bmi _t4
_t      stx VERA_L
        sta VERA_M
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        stz VERA_D0
        stz VERA_D0
        sty VERA_L
        sta VERA_M              ; (two lines on may be another 256)
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        stz VERA_D0
        stz VERA_D0
        adc #4                  ; (C = 0)
        dec gf_l
        bne _t
        rts
_t4     stx VERA_L
        sta VERA_M
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        sty VERA_L
        sta VERA_M
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        bit VERA_D1
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        stz VERA_D0
        adc #4
        dec gf_l
        bne _t4
        rts

gl_plain
_t      stx VERA_L
        sta VERA_M
        stz VERA_D0
        stz VERA_D0
        sty VERA_L
        sta VERA_M              ; (two lines on may be another 256)
        stz VERA_D0
        stz VERA_D0
        adc #4
        dec gf_l
        bne _t
        rts
