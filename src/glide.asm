; ===========================================================================
;  GLIDE - the pictures on the way from square to square
; ===========================================================================
; A step or a quarter turn takes STEP_TIME (12) ticks. Meanwhile the view is drawn from the places
; in between, as many as there is time for. As in C:
;   gl_step() {                                     // before each new view
;       if (the party is one step or turn away from where it was && gliding is on)
;           note the kind of move and the time;
;       k = ticks since then + GL_LEAD;             // when the picture will be seen
;       place = k < GL_LAST ? k : 0;                // 0: the still picture (cast.asm)
;   }
;   gl_view() {
;       fill gg, a map of 16 x 16 squares around the party;
;       for (i = 0; i < 96; i++) follow ray i to its wall;      // one for 2 columns
;       floor and ceiling, by VERA's "affine helper", where no wall will cover them;
;       for (c = 0; c < 192; c++) draw the wall of ray c / 2;   // odd columns: height between two rays
;   }
;   gl_things()                                     // monsters and items, scaled to their distance
; Everything is seen from the base square, the party's new one, looking along gb_d: squares f
; ahead and r to the right, eyes at (gl_f0, gl_r0), turned by an angle of up to 45 degrees.
; The rays and the floor are in glide2.asm, in bank 2, with the tables gt_* (tools\build_glide.py).

GL_LEAD = 2                     ; a picture is seen so many ticks after gl_step
GL_LAST = 10                    ; from here on it is the still one: it is the last to be drawn

; zero page
g_nr    = $bb                   ; distance * 256 of the ray's next square sideways,
g_nf    = $bd                   ; and forwards,
g_dr    = $bf                   ; from there to the one after it
g_df    = $c1
g_ar    = $c3                   ; the ray's direction * 16384: right, ahead
g_af    = $c5
g_sr    = $c7                   ; steps in gg
g_sf    = $c8
g_i     = $c9
g_j     = $ca
g_z     = $ce
g_sd    = $d0
g_u     = $d3
g_t     = $d4
g_fl    = $d5
g_n     = $d6
g_p     = $d8                   ; 4 bytes: product of
g_a     = $dc                   ; these two
g_b     = $de
g_m     = $d8

; work space, only for the picture being drawn
gg      = VIEWBUF               ; what is on square (f + 7) * 16 + r + 8, as in cgrid
gr_t    = VIEWBUF + 256         ; each ray's wall: texture,
gr_q    = VIEWBUF + 352         ; drawing routine,
gr_x    = VIEWBUF + 448         ; column of the texture
gd_q    = VIEWBUF + 544         ; and the open door before it, 0: none
gd_x    = VIEWBUF + 640
gm_map  = VIEWBUF + 736         ; which line of a picture each line of the sprite shows
gm_inv  = VIEWBUF + 800         ; and the first line that shows line n or a later one
gh_min  = VIEWBUF + 866         ; the lowest wall in each tile
gs_i    = VIEWBUF + 890         ; squares with a pit, plate or teleporter
gs_k    = VIEWBUF + 898         ; and which
g_near  = VIEWBUF + 906         ; items in sight
NNEAR   = 32
gl_c    = VIEWBUF + 938         ; the angle's cosine and sine, * 256
gl_s    = VIEWBUF + 940
gl_f0   = VIEWBUF + 942         ; the eyes, * 256
gl_r0   = VIEWBUF + 944
gl_dep  = VIEWBUF + 946
gl_rows = VIEWBUF + 948
gl_lim  = VIEWBUF + 949
gb_d    = VIEWBUF + 950
gs_n    = VIEWBUF + 951
NCAND   = 8
gc_z    = VIEWBUF + 952         ; squares with something on them: distance, high byte $ff: done
gc_zh   = VIEWBUF + 960
gc_x    = VIEWBUF + 968         ; to the right
gc_xh   = VIEWBUF + 976
gc_o    = VIEWBUF + 984         ; 1: the party's own, old or new
gc_tx   = VIEWBUF + 992         ; on the map
gc_ty   = VIEWBUF + 1000        ; (to 1008)

; the routine that draws a column of a monster or item: for each of 64 lines
;   ldy #line of the picture, lda (cptr),y, sta VERA_D0
; It lies where the still picture keeps its things, and is made at the start of each move
gm_code = cgrid
        .cerror GEND + 1 + 384 < 64 * 7 + 1

gl_colh .byte 0                 ; 1: the floor in the sets is not the still picture's; 2: and gm_code is made
gl_none .byte 1                 ; 1: no floor in video memory (gl_vram1)
gl_off  .byte 0                 ; 1: no gliding (key P)
gl_on   .byte 0                 ; 1: on the way
gl_p    .byte 0                 ; which picture (ticks), 0: the still one
gl_new  .byte 0                 ; 0: the move's first picture, or the still one
gl_t    .byte 0                 ; when the move began
gl_mv   .byte 0                 ; 0 forward, 1 right, 2 back, 3 left, 4 turn right, 5 turn left
gl_x    .byte 0                 ; where the last move went
gl_y    .byte 0
gl_d    .byte 0
gl_l    .byte $ff
        .if TEST
gl_hold .byte 0                 ; n: every move stays at its picture n
        .endif

gl_step lda gl_none
        ora fullscreen          ; (behind a full page)
        bne _still
        lda p_lvl
        cmp gl_l
        bne _still
        lda p_x
        cmp gl_x
        bne _new
        lda p_y
        cmp gl_y
        bne _new
        lda p_dir
        cmp gl_d
        bne _new
        lda gl_on
        beq _still
        lda #1
        sta gl_new
        bra _go
_new    lda gl_off
        bne _still
        jsr gl_which
        bcc _still
        lda #1
        sta gl_on
        stz gl_new
        lda frame
        sta gl_t
        jsr _here
_go     lda frame
        sec
        sbc gl_t
        clc
        adc #GL_LEAD
        .if TEST
        ldx gl_hold
        beq +
        txa
        bra _put
+
        .endif
        cmp #GL_LAST
        bcs _still
_put    sta gl_p
        rts
_still  stz gl_on
        stz gl_p
        stz gl_new
_here   lda p_x
        sta gl_x
        lda p_y
        sta gl_y
        lda p_dir
        sta gl_d
        lda p_lvl
        sta gl_l
        rts

; C = 1: the party has just made a step or a turn, gl_mv
gl_which
        lda p_x
        sec
        sbc gl_x
        sta tmp0
        lda p_y
        sec
        sbc gl_y
        sta tmp1
        lda p_dir
        sec
        sbc gl_d
        and #3
        beq _step
        ldx #4
        cmp #1
        beq +
        inx
        cmp #3
        bne _no
+       lda tmp0
        ora tmp1
        beq _yes
_no     clc
        rts
_step   ldx #3
-       lda dir_dx,x
        cmp tmp0
        bne +
        lda dir_dy,x
        cmp tmp1
        beq _is
+       dex
        bpl -
        bra _no
_is     txa
        sec
        sbc p_dir
        and #3
        tax
_yes    stx gl_mv
        sec
        rts

; ---------------------------------------------------------------------------
gl_view
-       lda gflip               ; the last one is still waiting to be shown
        bne -
        .if TEST                ; (as in cast_view)
        lda $9fb8
        sta tcyc
        lda $9fb9
        sta tcyc+1
        lda $9fba
        sta tcyc+2
        .endif
        lda lv_pal
        ora dark
        sta pal_new
        stz anim_on
        lda gl_colh
        bne +
        inc gl_colh
+       lda gback
        beq +
        lda #>V_VIEWSET
+       sta cset
        lda #DATA2_BANK
        sta RAM_BANK
        jsr gl_place
        lda #MAIN_BANK
        sta RAM_BANK
        jsr gl_grid
        lda #DATA2_BANK
        sta RAM_BANK
        jsr gl_rays
        jsr gl_floor

        ; the walls
        lda #$40                ; step 8: one line down
        sta VERA_H
        stz csrc                ; tbuf is empty
        stz ccol
_col    lda ccol
        lsr a
        tay
        bcs _odd
        lda gr_x,y
        sta cx
        lda gr_t,y
        sta ctex
        lda gr_q,y
        bra _q
_odd    lda gr_q,y              ; as high as between its neighbours, if they are the same wall
        cpy #95
        beq _q
        tax
        lda gr_t+1,y
        cmp ctex
        bne _own
        txa
        cmp #NMIP + 1
        bcs _near
        lda gr_q+1,y
        cmp #NMIP + 1
        bcs _own
        bra _avg
_near   lda gr_q+1,y
        cmp #NMIP + 1
        bcc _own
_avg    clc
        adc gr_q,y
        ror a
        bra _q
_own    txa
_q      sta cq
        tax
        lda q_half,x
        sta cn
        ldy ccol
        sta zbuf,y              ; for the sprites
        lda #64
        sec
        sbc cn
        jsr cast_addr
        ldy ctex
        cpy #$7f
        bne +
        lda cn                  ; the end of the light
        asl a
        jsr clear_n
        bra _door
+       tya
        and #$40
        beq +
        tya
        and #$3f
        tay
        jsr tex_half
        jsr tex_draw
        bra _door
+       ldx cq
        jsr tex_col
        jsr tex_draw
_door   lda ccol
        lsr a
        tay
        lda gd_q,y
        beq _next
        ldx cx                  ; (the next column needs the wall's)
        phx
        ldx ctex
        phx
        sta cq
        lda gd_x,y
        sta cx
        jsr cast_arch
        pla
        sta ctex
        pla
        sta cx
_next   inc ccol
        lda ccol
        cmp #192
        bne _col
        lda #MAIN_BANK
        sta RAM_BANK
        rts

; gg = what is on each square the rays can reach; gs_*: what lies on the floor
gl_grid stz gs_n
        lda light               ; squares are lit up to so far ahead
        inc a
        inc a
        sta gl_lim
        ldx gb_d                ; one step ahead and one to the right on the map
        jsr _step
        sta cgf
        stx cgf+1
        lda gb_d
        inc a
        and #3
        tax
        jsr _step
        sta cgr
        stx cgr+1
        ldx p_x
        ldy p_y
        jsr cellat
        ; gl_dep = how far ahead of the eyes a square's middle is, + 1.5
        lda #<384
        sec
        sbc gl_f0
        sta gl_dep
        lda #>384
        sbc gl_f0+1
        sta gl_dep+1
        lda gl_s                ; 8 to the left
        sta gtmp
        lda gl_s+1
        ldx #3
-       asl gtmp
        rol a
        dex
        bne -
        tay
        lda gl_dep
        sec
        sbc gtmp
        sta gl_dep
        tya
        eor #$ff
        adc gl_dep+1
        sta gl_dep+1
        lda cp
        sta cgs
        lda cp+1
        sta cgs+1
        ldx #8
-       lda cgs
        sec
        sbc cgr
        sta cgs
        lda cgs+1
        sbc cgr+1
        sta cgs+1
        dex
        bne -
        ldx #1                  ; rows -1 to 4, or turning -2 to 7
        lda #6
        ldy gl_mv
        cpy #4
        bcc +
        inx
        lda #10
+       sta gl_rows
        stx gtmp
-       lda cgs
        sec
        sbc cgf
        sta cgs
        lda cgs+1
        sbc cgf+1
        sta cgs+1
        lda gl_dep
        sec
        sbc gl_c
        sta gl_dep
        lda gl_dep+1
        sbc gl_c+1
        sta gl_dep+1
        dex
        bne -
        lda #7
        sec
        sbc gtmp
        asl a
        asl a
        asl a
        asl a
        tax
_row    lda cgs
        sta cgp
        lda cgs+1
        sta cgp+1
        lda gl_dep
        sta g_z
        lda gl_dep+1
        sta g_z+1
        lda #16
        sta cgn
_sq     lda g_z+1
        cmp gl_lim
        bcs _dark               ; beyond the light, or behind
        lda (cgp)
        jsr cell_kind
        cmp #0
        beq _put
        bmi _put
        cmp #5
        beq _put
        ldy gs_n                ; on the floor
        cpy #8
        bcs +
        sta gs_k,y
        txa
        sta gs_i,y
        inc gs_n
+       lda #0
        bra _put
_dark   lda #$ff
_put    sta gg,x
        inx
        lda cgp
        clc
        adc cgr
        sta cgp
        lda cgp+1
        adc cgr+1
        sta cgp+1
        lda g_z
        clc
        adc gl_s
        sta g_z
        lda g_z+1
        adc gl_s+1
        sta g_z+1
        dec cgn
        bne _sq
        lda cgs
        clc
        adc cgf
        sta cgs
        lda cgs+1
        adc cgf+1
        sta cgs+1
        lda gl_dep
        clc
        adc gl_c
        sta gl_dep
        lda gl_dep+1
        adc gl_c+1
        sta gl_dep+1
        dec gl_rows
        bne _row
        rts
_step   ldy dir_dy,x
        lda dir_dx,x
        tax
        jmp cast_delta

; ---------------------------------------------------------------------------
; monsters and items: find their squares, then draw them, the nearest first
gl_things
        jsr clear_sprites
        stz gl_nc
        stz gl_nn
        stz gl_page
        ldy #0
_mon    cpy lvmon_n
        beq _objs
        ldx lvmon,y
        lda m_type,x
        beq +
        phy
        ldy m_y,x
        lda m_x,x
        jsr gl_cand
        ply
+       iny
        bra _mon
_objs   ldx #NOBJ-1
_obj    lda o_type,x
        beq _nexto
        lda o_lvl,x
        cmp p_lvl
        bne _nexto
        lda o_x,x               ; quickly: near at all?
        sec
        sbc p_x
        clc
        adc #4
        cmp #9
        bcs _nexto
        ldy gl_nn
        cpy #NNEAR
        beq _draw
        txa
        sta g_near,y
        phx
        ldy o_y,x
        lda o_x,x
        jsr gl_cand
        plx
        bcc _nexto
        inc gl_nn
_nexto  dex
        cpx #$ff
        bne _obj
_draw   lda gl_nc
        beq _r
        lda gl_colh
        lsr a                   ; (2)
        bne _next
        lda #2
        sta gl_colh
        ldx #6                  ; make gm_code: the first line, then each like the one before
-       lda _code,x
        sta gm_code,x
        dex
        bpl -
        inx
-       lda gm_code,x
        sta gm_code + 7,x
        inx
        bne -
-       lda gm_code + 256,x
        sta gm_code + 263,x
        inx
        cpx #64 * 7 - 256 - 7 + 1
        bne -
_next   ldx gl_nc               ; the nearest that is left
        beq _r
        ldy #$ff
        lda #$ff
        sta tmp1
        sta tmp0
-       dex
        bmi +
        lda gc_z,x
        cmp tmp0
        lda gc_zh,x
        sbc tmp1
        bcs -
        lda gc_z,x
        sta tmp0
        lda gc_zh,x
        sta tmp1
        txa
        tay
        bra -
+       tya
        bmi _r
        jsr gl_square
        bra _next
_r      rts
_code   .byte $a0, 0, $b1, cptr, $8d, <VERA_D0, >VERA_D0
gl_nc   .byte 0
gl_nn   .byte 0
gl_page .byte 0                 ; next free page of video memory for sprites

; something is at A, Y on the map: C = 1 if it can be in sight. Its square goes into gc_*
gl_cand sta tx
        sty ty
        sec
        sbc p_x
        sta idx
        tya
        sec
        sbc p_y
        sta idy
        ldy gb_d                ; ahead -> tmp0, right -> tmp1
        beq _n
        dey
        beq _e
        dey
        beq _s
        ldx #0                  ; west: f = -dx, r = -dy
        txa
        sec
        sbc idx
        sta tmp0
        txa
        sec
        sbc idy
        bra _rot
_n      lda #0
        sec
        sbc idy
        sta tmp0
        lda idx
        bra _rot
_e      lda idx
        sta tmp0
        lda idy
        bra _rot
_s      lda idy
        sta tmp0
        lda #0
        sec
        sbc idx
_rot    sta tmp1

        ; only what the still pictures at either end of the move show
        stz tmp2                ; 1: the party's own square, the old or the new one
        lda tmp0
        ora tmp1
        beq _own
        ldx gl_mv
        cpx #4
        bcs _turn
        lda tmp0                ; ... the old one
        cmp _oldf,x
        bne +
        lda tmp1
        cmp _oldr,x
        beq _own
+       lda tmp0                ; steps: 1 to 3 ahead of either (4 ahead when backing off)
        beq _no
        cmp #5
        bcs _no
        lda tmp1
        clc
        adc _addr,x
        cmp _maxr,x
        bcc _yes
_no     clc
        rts
_turn   lda tmp1                ; turns: 1 to 3 ahead, or to the side
        inc a
        cmp #3
        bcs +
        lda tmp0
        dec a
        cmp #3
        bcc _yes
+       lda tmp0
        inc a
        cmp #3
        bcs _no
        lda tmp1
        bit gl_s+1              ; (the other facing is to the left)
        bpl +
        eor #$ff
        inc a
+       dec a
        cmp #3
        bcs _no
        bra _yes
_oldf   .char -1, 0, 1, 0
_oldr   .char 0, -1, 0, 1
_addr   .byte 1, 2, 1, 1
_maxr   .byte 3, 4, 3, 4
_own    inc tmp2

_yes    lda tmp0                ; dark there?
        asl a
        asl a
        asl a
        asl a
        clc
        adc tmp1
        clc
        adc #7 * 16 + 8
        tax
        lda tmp2
        bne +
        lda gg,x
        cmp #$ff
        beq _no
+       ldx gl_nc               ; known already?
        beq _add
-       lda gc_tx-1,x
        cmp tx
        bne +
        lda gc_ty-1,x
        cmp ty
        beq _ok
+       dex
        bne -
        ldx gl_nc
        cpx #NCAND
        beq _no
_add    lda tx
        sta gc_tx,x
        lda ty
        sta gc_ty,x
        lda tmp2
        sta gc_o,x
        stx g_i
        lda gl_mv
        cmp #4
        bcs _angle
        lda #0                  ; straight: z = f - f0, x = r - r0
        sec
        sbc gl_f0
        sta gc_z,x
        lda tmp0
        sbc gl_f0+1
        sta gc_zh,x
        lda #0
        sec
        sbc gl_r0
        sta gc_x,x
        lda tmp1
        sbc gl_r0+1
        sta gc_xh,x
        lda tmp2
        beq _in
        jsr _near               ; its own: z = .65 + .35 z
        bra _in
_angle  lda tmp2
        beq +
        stz gc_z,x              ; (what the party stands on turns with it)
        stz gc_zh,x
        stz gc_x,x
        stz gc_xh,x
        jsr _near
        bra _in
+       ldy tmp0                ; z = f * cos + r * sin
        jsr _cos
        sta gc_z,x
        tya
        sta gc_zh,x
        ldy tmp1
        jsr _sin
        clc
        adc gc_z,x
        sta gc_z,x
        tya
        adc gc_zh,x
        sta gc_zh,x
        ldy tmp1                ; x = r * cos - f * sin
        jsr _cos
        sta gc_x,x
        tya
        sta gc_xh,x
        ldy tmp0
        jsr _sin
        sta gtmp
        lda gc_x,x
        sec
        sbc gtmp
        sta gc_x,x
        sty gtmp
        lda gc_xh,x
        sbc gtmp
        sta gc_xh,x
_in     lda gc_zh,x             ; too near, or behind
        bmi +
        bne ++
        lda gc_z,x
        bmi ++
+       jmp _no
+       inc gl_nc
_ok     sec
        rts
; YA = Y * cosine or sine, Y -4 to 4. Keeps X
_cos    lda gl_c
        sta g_a
        lda gl_c+1
        sta g_a+1
        bra _times
_sin    lda gl_s
        sta g_a
        lda gl_s+1
        sta g_a+1
_times  stz g_p
        stz g_p+1
        tya
        php
        bpl +
        eor #$ff
        inc a
+       tay
        beq +
-       lda g_p
        clc
        adc g_a
        sta g_p
        lda g_p+1
        adc g_a+1
        sta g_p+1
        dey
        bne -
+       plp
        bpl +
        sec
        lda #0
        sbc g_p
        sta g_p
        lda #0
        sbc g_p+1
        sta g_p+1
+       lda g_p
        ldy g_p+1
        rts
_near   lda gc_z,x
        sta g_a
        lda gc_zh,x
        sta g_a+1
        lda #90
        sta g_b
        stz g_b+1
        jsr fxmul
        ldx g_i
        lda g_p+1
        clc
        adc #166
        sta gc_z,x
        lda g_p+2
        adc #0
        sta gc_zh,x
        rts

; g_p (4 bytes) = g_a * g_b, by VERA. All have a sign. Keeps X and Y
fxmul   lda #4
        sta VERA_CTRL
        lda #$40                ; writes store the cache: here, the product
        sta FX_CTRL
        lda #$90
        sta FX_MULT
        lda #12
        sta VERA_CTRL
        lda g_a
        sta FX_CACHE
        lda g_a+1
        sta FX_CACHE+1
        lda g_b
        sta FX_CACHE+2
        lda g_b+1
        sta FX_CACHE+3
        stz VERA_L
        lda #>V_MUL
        sta VERA_M
        lda #V_MUL >> 16
        sta VERA_H
        stz VERA_D0
        lda #4
        sta VERA_CTRL
        stz FX_CTRL
        stz FX_MULT
        stz VERA_CTRL
        stz VERA_L
        lda #VSTEP1 | (V_MUL >> 16)
        sta VERA_H
        lda VERA_D0
        sta g_p
        lda VERA_D0
        sta g_p+1
        lda VERA_D0
        sta g_p+2
        lda VERA_D0
        sta g_p+3
        rts
        .cerror (<V_MUL) != 0

; draw what is on square Y of gc_*
gl_square
        lda gc_tx,y
        sta tx
        lda gc_ty,y
        sta ty
        lda gc_o,y
        sta gl_own
        lda gc_x,y
        sta g_a
        lda gc_xh,y
        sta g_a+1
        lda gc_z,y
        sta g_z
        lda gc_zh,y
        sta g_z+1
        lda #$ff                ; done
        sta gc_zh,y
        sta gc_z,y

        lda #64                 ; gl_iz = 32 / z, * 256: half the height of a wall there
        sta tmp0
        stz tmp1
        stz gl_iz
        stz gl_iz+1
        ldy #15
-       asl tmp0
        rol tmp1
        lda tmp0
        cmp g_z
        lda tmp1
        sbc g_z+1
        bcc +
        sta tmp1
        lda tmp0
        sbc g_z                 ; (its borrow is in tmp1 already: C = 1 before it)
        sta tmp0
        sec
+       rol gl_iz
        rol gl_iz+1
        dey
        bne -

        lda gl_iz               ; its middle: 96 + 64 * x / z
        sta g_b
        lda gl_iz+1
        sta g_b+1
        jsr fxmul
        lda g_p+2               ; far outside the view?
        asl a
        lda g_p+3
        adc #0
        beq +
        rts
+       lda g_p+2
        clc
        adc #62
        cmp #124
        bcc +
        rts
+       asl g_p+1
        lda g_p+2
        rol a
        ldx #0
        bcc +
        dex
+       clc
        adc #96
        sta gl_sx
        txa
        adc #0
        sta gl_sx+1

        ldx #0                  ; which size of picture: nearest to z
        lda gl_own
        beq +
        lda g_z+1
        bne +
        lda g_z
        cmp #207
        bcc _size
+       inx
        lda g_z
        cmp #<362
        lda g_z+1
        sbc #>362
        bcc _size
        inx
        lda g_z
        cmp #<627
        lda g_z+1
        sbc #>627
        bcc _size
        inx
_size   stx gl_size
        lda gl_iz               ; gl_scale: dots a texel
        sta g_a
        lda gl_iz+1
        sta g_a+1
        lda _zp_lo,x
        sta g_b
        lda _zp_hi,x
        sta g_b+1
        jsr fxmul
        lda g_p+2
        sta gl_scale
        lda g_p+3
        sta gl_scale+1
        lda g_z                 ; gl_tex: texels a dot
        sta g_a
        lda g_z+1
        sta g_a+1
        lda _rz_lo,x
        sta g_b
        lda _rz_hi,x
        sta g_b+1
        jsr fxmul
        lda g_p+1
        sta gl_tex
        lda g_p+2
        sta gl_tex+1
        cpx #1                  ; the biggest pictures do not grow
        bne +
        lda gl_tex+1
        bne +
        stz gl_tex
        inc gl_tex+1
        stz gl_scale
        lda #1
        sta gl_scale+1
+
        jsr clear_slots         ; the items there, as in the still picture
        lda #4
        sta ibest
        sta ibest+1
        sta ibest+2
        ldy #0
_item   cpy gl_nn
        beq _items
        ldx g_near,y
        lda o_x,x
        cmp tx
        bne _nexti
        lda o_y,x
        cmp ty
        bne _nexti
        phy
        ldy #1                  ; (the middle one of its columns)
        lda ibest,y
        cmp #4
        bne +
        lda gl_size
        sta th_d
        lda #96
        sta th_x
        jsr pile_new
        bra ++
+       jsr pile_add
+       ply
_nexti  iny
        bra _item
_items  jsr mon_at
        bcc _nomon
        ldy gl_size
        beq _nomon              ; (never on the party's own square)
        tya
        sta s_d
        lda #96
        sta s_x
        lda m_flash,x
        sta s_fl
        lda m_type,x
        dec a
        asl a
        asl a
        clc
        adc mon_view,y
        sta s_pic
        cpy #1                  ; attacking
        bne _nomon
        lda atk_t
        beq _nomon
        cpx atk_m
        bne _nomon
        inc s_pic
        lda #3
        sta s_dy
_nomon  lda ibest+1
        cmp #4
        beq +
        jsr item_slots
+       jmp draw_slots
_zp_lo  .byte <1331, <2048, <4096, <6144        ; (.65, 1, 2, 3 squares: * 2048
_zp_hi  .byte >1331, >2048, >4096, >6144
_rz_lo  .byte <394, <256, <128, <85             ; and 256 / them)
_rz_hi  .byte >394, >256, >128, >85
gl_own  .byte 0
gl_iz   .word 0
gl_sx   .word 0
gl_size .byte 0
gl_scale .word 0
gl_tex  .word 0
gl_sc   .word 0                 ; for this slot: as gl_scale
gl_st   .word 0                 ; and gl_tex
gl_fy   .byte 0                 ; line of the floor
gl_pic  .byte 0
gl_w    .byte 0
gl_h    .byte 0

; slot X, on the way: as draw_slot, but scaled
gl_slot lda s_fl,x
        sta th_fl
        ldy #3
-       lda gl_scale,y          ; (and gl_tex)
        sta gl_sc,y
        dey
        bpl -
        lda gl_iz               ; the floor there
        asl a
        lda gl_iz+1
        adc #0
        sta th_lim
        clc
        adc #64
        sta gl_fy
        phx
        jsr boss_check          ; (boss.asm)
        plx
        .if PIC_BOSS < 255
        bcs _near
        cmp #PIC_BOSS + 2
        bcc _pic
        cmp #PIC_BOSS + 4
        bcs _pic
        bra _boss
_near   lsr gl_st+1             ; up close: the picture for twice as far, twice as big,
        ror gl_st
        asl gl_sc
        rol gl_sc+1
        lda gl_sc               ; but at most the 64 lines of a sprite
        cmp #<341
        lda gl_sc+1
        sbc #>341
        bcc +
        lda #<341
        sta gl_sc
        lda #>341
        sta gl_sc+1
        lda #192
        sta gl_st
        stz gl_st+1
+       lda #PIC_BOSS + 2
_boss   stz s_dy,x
        pha                     ; it looks half as near again
        lda th_lim
        lsr a
        adc th_lim
        cmp #64
        bcc +
        lda #64
+       sta th_lim
        clc
        adc #64
        cmp #112
        bcc +
        lda #112
+       sta gl_fy
        pla
_pic
        .endif
        sta gl_pic
        tay
        lda gl_sc
        sta g_b
        lda gl_sc+1
        sta g_b+1
        lda s_dy,x
        sta gtmp
        lda s_x,x               ; left edge
        sec
        sbc #96
        clc
        adc pic_x,y
        jsr _mul
        clc
        adc gl_sx
        sta th_x
        txa
        adc gl_sx+1
        sta th_xh
        lda pic_w,y             ; columns and lines
        jsr _dim
        sta gl_w
        sta th_w
        lda pic_h,y
        jsr _dim
        sta gl_h
        lda pic_t,y             ; top edge
        sec
        sbc gtmp
        jsr _mul
        sta gtmp
        lda gl_fy
        sec
        sbc gtmp
        ldx th_at
        cpx #NSPR * 8
        bcs _r                  ; (no more sprites)
        sta sprattr+4,x
        lda th_x
        sta sprattr+2,x
        lda th_xh
        and #3
        sta sprattr+3,x
        lda gl_h
        jsr spr_size
        lda th_sw               ; its video memory: pages
        lsr a
        lsr a
        lsr a
        sta tmp0                ; 1, 2, 4 or 8
        lda th_sh
        lsr a
        lsr a
        lsr a
        tax
        lda #0
-       clc
        adc tmp0
        dex
        bne -
        adc #3                  ; (C = 0) 64 bytes each
        lsr a
        lsr a
        clc
        adc gl_page
        cmp #>V_SPRSET
        beq +
        bcs _r2
+       ldx gl_page
        sta gl_page
        txa
        jsr spr_addr
        jmp gl_cols
_r2     ldx th_at
        stz sprattr+6,x
_r      rts
; A (with a sign) * g_b / 256, to XA. Keeps Y
_mul    ldx #0
        sta g_a
        cmp #0
        bpl +
        dex
+       stx g_a+1
        jsr fxmul
        lda g_p+1
        ldx g_p+2
        rts
_dim    sta g_a                 ; the same without a sign, 1 to 64
        stz g_a+1
        jsr fxmul
        lda g_p+2
        bne +
        lda g_p+1
        beq ++
        cmp #65
        bcc _r
+       lda #64
        rts
+       lda #1
        rts

; picture gl_pic, gl_w columns and gl_h lines big, into the sprite
gl_cols lda gl_st+1             ; gm_map: line n of the sprite shows line (n + 1/2) * gl_st
        lsr a
        sta tmp1
        lda gl_st
        ror a
        sta tmp0
        lda #<(gm_code + 1)
        sta g_a
        lda #>(gm_code + 1)
        sta g_a+1
        ldx #0
        ldy #0                  ; gm_inv: the other way around
_line   lda tmp1
        sta gm_map,x
        sta (g_a)
        lda g_a
        clc
        adc #7
        sta g_a
        bcc +
        inc g_a+1
+
-       cpy tmp1
        beq +
        bcs ++
+       txa
        sta gm_inv,y
        iny
        cpy #65
        bne -
+       lda tmp0
        clc
        adc gl_st
        sta tmp0
        lda tmp1
        adc gl_st+1
        sta tmp1
        inx
        cpx gl_h
        bne _line
        txa
-       cpy #65
        bcs +
        sta gm_inv,y
        iny
        bra -
+
        ldy gl_pic
        lda pic_lo,y
        sta bgp
        lda pic_hi,y
        sta bgp+1
        lda pic_bank,y
        sta RAM_BANK
        lda th_step
        ora #V_SPR >> 16
        sta VERA_H
        stz th_c
        lda gl_st+1             ; the columns in the same way
        lsr a
        tax
        lda gl_st
        ror a
        sta tmp0
        txa
        beq _col
        jsr _skip
_col    lda th_c
        sta VERA_L
        lda th_v
        sta VERA_M
        lda th_c
        cmp gl_w
        bcs _blank              ; right of the picture
        ldx th_x
        lda th_xh
        bne _blank              ; left or right of the view
        cpx #192
        bcs _blank
        lda th_lim
        cmp zbuf,x
        bcc _blank              ; the wall is nearer
        lda (bgp)               ; lines to skip
        tax
        ldy #1
        clc
        adc (bgp),y
        tay
        lda gm_inv,y
        sta th_k                ; the first line below it
        lda bgp                 ; cptr: where its line 0 would be
        stx gtmp
        clc
        adc #2
        sta cptr
        lda bgp+1
        adc #0
        sta cptr+1
        lda cptr
        sec
        sbc gtmp
        sta cptr
        bcs +
        dec cptr+1
+       lda gm_inv,x
        sta th_n
        jsr clear_n
        ldx th_n
        cpx th_k
        bcs _rest
        lda th_fl
        bne _flash
        txa                     ; from there in gm_code
        ldx #0
        jsr _line7
        lda th_k                ; to here: it returns
        ldx #2
        jsr _line7
        lda #$60
        sta (g_b)
        jsr _code
        lda #$a0
        sta (g_b)
_rest   lda th_sh
        sec
        sbc th_k
        jsr clear_n
        bra _next
_flash  ldy gm_map,x            ; just hit: in white
        lda (cptr),y
        tay
        lda flashcol,y
        sta VERA_D0
        inx
        cpx th_k
        bne _flash
        bra _rest
_blank  lda th_sh
        jsr clear_n
_next   lda tmp0                ; on by so many of the picture's columns
        clc
        adc gl_st
        sta tmp0
        lda gl_st+1
        adc #0
        beq +
        ldy th_c                ; (not beyond the last)
        iny
        cpy gl_w
        bcs +
        jsr _skip
+       inc th_x
        bne +
        inc th_xh
+       inc th_c
        lda th_c
        cmp th_sw
        bne _col
        lda #MAIN_BANK
        sta RAM_BANK
        rts
_code   jmp (g_a)
_line7  sta gtmp                ; g_a (X = 0) or g_b (2) = gm_code + 7 * A
        stz g_a+1,x
        asl a
        asl a
        rol g_a+1,x
        asl a
        rol g_a+1,x
        sec
        sbc gtmp
        bcs +
        dec g_a+1,x
+       clc
        adc #<gm_code
        sta g_a,x
        lda g_a+1,x
        adc #>gm_code
        sta g_a+1,x
        rts
_skip   tax
        ldy #1
-       lda (bgp),y
        sec
        adc #1                  ; its pixels + 2
        adc bgp
        sta bgp
        bcc +
        inc bgp+1
+       dex
        bne -
        rts

; ---------------------------------------------------------------------------
; (these two read tables in bank 2, which must be selected)
; from gl_mv and gl_p: where the eyes are, and where the rays start
gl_place
        stz gl_f0
        stz gl_f0+1
        stz gl_r0
        stz gl_r0+1
        lda p_dir
        sta gb_d
        ldx gl_p
        lda gl_mv
        cmp #4
        bcs _turn
        ldy #6                  ; straight ahead
        sty gl_ang
        ldy #7 * 16 + 8
        sty gl_own0
        ldy gt_t_lo,x           ; so far still to go
        cmp #1
        beq _right
        cmp #2
        beq _back
        cmp #3
        beq _left
        jsr _neg                ; forward: behind the base square
        sta gl_f0
        stx gl_f0+1
        lda #256 - 16
        bra _near
_right  jsr _neg
        sta gl_r0
        stx gl_r0+1
        lda #256 - 1
        bra _near
_back   sty gl_f0
        cpy #128                ; (half way: the first of the two)
        beq _old
        lda #16
        bra _near
_left   sty gl_r0
        lda #1
_near   cpy #129                ; nearer to the old one: the rays start there
        bcc _frac
        bra _o
_old    lda #16
_o      clc
        adc gl_own0
        sta gl_own0
_frac   lda #128                ; from the eyes to the next border: ahead,
        sec
        sbc gl_f0
        bne +
        dec a
+       sta gl_nf0
        lda #128                ; to the right and left
        sec
        sbc gl_r0
        bne +
        ldy gl_mv
        cpy #1
        bne +
        dec a
+       sta gl_frp
        eor #$ff
        sta gl_frm
        bra _cos
_neg    tya                     ; XA = -Y (Y > 0)
        eor #$ff
        inc a
        ldx #$ff
        rts

_turn   lda #7 * 16 + 8
        sta gl_own0
        cpx #7
        bcs _late
        lda gl_mv               ; first half: from the old facing
        lsr a                   ; (C = 1: to the left)
        txa
        bcs +
        adc #6                  ; angles 7-12: to the right
        sta gl_ang
        dec gb_d
        bra ++
+       eor #$ff                ; 6 - k
        adc #6                  ; (C = 1)
        sta gl_ang
        inc gb_d
+       lda gb_d
        and #3
        sta gb_d
        bra _cos
_late   lda gl_mv               ; then from the new one, on the other side
        lsr a
        bcs +
        txa                     ; 6 - (12 - k)
        sbc #5                  ; (C = 0)
        bra ++
+       txa                     ; 6 + 12 - k
        eor #$ff
        adc #18                 ; (C = 1)
+       sta gl_ang
_cos    ldx gl_ang
        lda gt_c_lo,x
        sta gl_c
        lda gt_c_hi,x
        sta gl_c+1
        lda gt_s_lo,x
        sta gl_s
        lda gt_s_hi,x
        sta gl_s+1
        rts
gl_ang  .byte 0                 ; angle / 7.5 + 6, to the right
gl_own0 .byte 0                 ; the eyes' square in gg
gl_nf0  .byte 0                 ; steps: distance * 256 from there to the borders
gl_frp  .byte 0
gl_frm  .byte 0

; ---------------------------------------------------------------------------
; the floor's tiles (gen\glide.bin) came with the splash picture, which goes as far as
; $12c00: out of the way of what the game puts there, their darker colours into VIEWBUF
V_GLIDE = $12c00
gl_vram1
        #vaddr V_GLIDE
        ldx #0
-       lda VERA_D0
        cmp _id,x
        bne _r                  ; an older SPLASH.BIN: no gliding
        inx
        cpx #6
        bne -
        #vaddr V_GLIDE + 16
        ldx #0
-       lda VERA_D0
        sta VIEWBUF,x
        inx
        bne -
        lda #1
        sta VERA_CTRL
        #vaddr V_FTILE0
        stz VERA_CTRL
        ldy #20
-       lda VERA_D0
        sta VERA_D1
        inx
        bne -
        dey
        bne -
        stz gl_none
_r      rts
_id     .byte $47, $4c, $49, $44, $45, $31

; once the rest of video memory is set up: the second shade, and the maps
gl_vram2
        lda #1
        sta VERA_CTRL
        #vaddr V_FTILE1
        stz VERA_CTRL
        #vaddr V_FTILE0
        ldx #0
        ldy #20
-       phx
        ldx VERA_D0
        lda VIEWBUF,x
        sta VERA_D1
        plx
        inx
        bne -
        dey
        bne -
        #vaddr V_FMAP
        ldy #0                  ; 32 rows of 32 tiles
_row    ldx #0
-       tya
        asl a                   ; row & 3 * 4 + column & 3
        asl a
        and #12
        sta g_u
        txa
        and #3
        ora g_u
        phx
        tax
        lda gt_tile,x
        plx
        sta VERA_D0
        inx
        cpx #32
        bne -
        iny
        cpy #32
        bne _row
        #vaddr V_FMAP + GT_CMAP * 64
        ldy #0                  ; and 8 of 8 of the ceiling
_row2   ldx #0
-       tya
        asl a
        asl a
        and #12
        sta g_u
        txa
        and #3
        ora g_u
        phx
        tax
        lda gt_tile + 64,x
        plx
        sta VERA_D0
        inx
        cpx #8
        bne -
        iny
        cpy #8
        bne _row2
        rts
