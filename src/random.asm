; ===========================================================================
;  RANDOM - dungeons made on the spot, open once the Heartstone has been taken
; ===========================================================================
; A dungeon is a 16-bit number, rd_seed: the same one always gives the same
; levels, so a level is simply made again on every visit and the save only
; needs the number (besides doors, monsters and so on, as for the built-in
; levels). RD_VER must change with anything here or in the rd_ tables that
; makes other levels out of the same number: older saves are then refused.
;
; A level is 3 x 3 cells of 10 x 10 squares, each with a room (or only a
; crossing). As in C:
;   places();                               // where all the stairs are
;   for (c = 0; c < 9; c++) dig_room(c);
;   shuffle(edges);                         // the 12 pairs of neighbours
;   for (e = 0; e < 12; e++)
;       if (label[a] != label[b]) { corridor(a, b); merge labels; }
;       else if (rnd(3) == 0) corridor(a, b);    // a way round
;   stairs, fountain, shrine, items, monsters;
; So every room can be reached, whatever the numbers. Stairs, fountain and
; shrine only ever replace wall. The stairs are in the wall above a room; the
; whole dungeon is mirrored and turned one of 8 ways (rd_xy).

RD_VER  = 1
RD_DOORS = 8                    ; most doors on a level
RD_KINDS = 5                    ; monster types a level picks from
        .cerror MAXDOOR < RD_DOORS, "MAXDOOR"

; what a save keeps of a random dungeon, in front of its explored bits
rd_seed = lv_expl
rd_sver = lv_expl + 2
RD_EXPL = lv_expl + 4

rd_on   .byte 0                 ; 1: the party is in a random dungeon
rd_open .byte 0                 ; 1: they can be chosen on the title page
lv_pal  .byte 0                 ; the level's palettes (pal_lvl)

        .virtual LEVBUF + 512   ; (the lists of items and monsters are at LEVBUF)
gr_lo   .fill 1                 ; random numbers
gr_hi   .fill 1
gx      .fill 1                 ; square, before rd_xy
gy      .fill 1
gv      .fill 1
gpx     .fill 1                 ; and after it
gpy     .fill 1
rd_or   .fill 1                 ; how the dungeon is turned
px      .fill NLEV + 1          ; stairs up of each level = down of the one before.
py      .fill NLEV + 1          ; [0]: the start; [NLEV]: the Heartstone is
pc      .fill NLEV + 1          ; in that room. pc: the cell
rm_x    .fill 9                 ; rooms
rm_y    .fill 9
rm_w    .fill 9
rm_h    .fill 9
rm_l    .fill 9                 ; label: the same where there is a way
eo      .fill 12                ; the edges in random order
ei      .fill 1
ea      .fill 1                 ; the rooms of an edge
eb      .fill 1
eloop   .fill 1                 ; not 0: not needed to reach all rooms
eend    .fill 1                 ; where the corridor turns, and where to
eto     .fill 1
rc      .fill 1
rtry    .fill 1
ronly   .fill 1                 ; rd_spot: only this room, not that room
rnot    .fill 1
rdoors  .fill 1
rn      .fill 1
rlist   .fill 1                 ; end of the lists at LEVBUF
rcount  .fill 1                 ; and where the count is of the one being made
        .endv

cell_x  .byte 1, 11, 21, 1, 11, 21, 1, 11, 21
cell_y  .byte 1, 1, 1, 11, 11, 11, 21, 21, 21
edge_a  .byte 0, 1, 3, 4, 6, 7, 0, 1, 2, 3, 4, 5        ; the first 6: side by side
edge_b  .byte 1, 2, 4, 5, 7, 8, 3, 4, 5, 6, 7, 8        ; the others: one above the other

; ---------------------------------------------------------------------------
; a new random dungeon, after new_game with rd_on = 1
rd_new  jsr ENTROPY
        stx rd_seed
        eor frame
        eor rngA
        sta rd_seed+1
        lda #RD_VER
        sta rd_sver
        stz rd_sver+1
        jsr rd_places
        stz p_lvl               ; from level 1, also with build.ps1 -Level
        lda px
        sta gx
        lda py
        inc a
        sta gy
        jsr rd_xy
        stx p_x
        sty p_y
        ldx rd_or
        lda _dirs,x
        sta p_dir
        rts
_dirs   .byte 2, 0, 2, 0, 1, 3, 1, 3    ; away from the wall

; random numbers of its own, so that they always come out the same
rd_rand lda gr_hi
        lsr a
        lda gr_lo
        ror a
        eor gr_hi
        sta gr_hi
        ror a
        eor gr_lo
        sta gr_lo
        eor gr_hi
        sta gr_hi
        rts

rd_n    sta mul_b               ; A = n -> A = 0..n-1 (X, Y kept)
        jsr rd_rand
        jsr mulhi
        ora #0                  ; (Z set when it is 0)
        rts

rd_mix  lda gr_lo               ; never 0, and away from its neighbours
        ora gr_hi
        bne +
        inc gr_lo
+       ldx #16
-       jsr rd_rand
        dex
        bne -
        rts

; where the stairs of all the levels are
rd_places
        lda rd_seed
        sta gr_lo
        lda rd_seed+1
        sta gr_hi
        jsr rd_mix
        and #7
        sta rd_or
        lda #9
        jsr rd_n
        sta pc
        ldx #0
_p      ldy pc,x
        lda #5
        jsr rd_n
        clc
        adc #2
        adc cell_x,y
        sta px,x
        lda #3
        jsr rd_n
        sec
        adc cell_y,y
        sta py,x
        inx
        cpx #NLEV + 1
        beq _r
        lda #8                  ; the next ones in another cell
        jsr rd_n
        sec
        adc pc-1,x
        cmp #9
        bcc +
        sbc #9
+       sta pc,x
        bra _p
_r      rts

; X, Y (and gpx, gpy) = the square gx, gy on the map
rd_xy   ldx gx
        ldy gy
        lda rd_or
        lsr a
        bcc +
        pha
        tya
        eor #31
        tay
        pla
+       lsr a
        bcc +
        pha
        txa
        eor #31
        tax
        pla
+       lsr a
        bcc +
        stx gpy
        sty gpx
        ldx gpx
        ldy gpy
        rts
+       stx gpx
        sty gpy
        rts

rd_get  phx                     ; A = the square (X, Y kept)
        phy
        jsr rd_xy
        jsr cellat
        ply
        plx
        rts

rd_floor lda #T_FLOOR
rd_put  sta gv                  ; the square = A (X, Y kept)
        phx
        phy
        jsr rd_xy
        jsr cellat
        lda gv
        sta (cp),y
        ply
        plx
        rts

; ---------------------------------------------------------------------------
; level p_lvl: the map, lvmask, and its items and monsters as in a level file;
; ptr0 at them (as after unpack_level)
rd_level
        jsr rd_places
        lda p_lvl
        asl a
        asl a
        asl a
        eor gr_lo
        sta gr_lo
        lda p_lvl
        eor gr_hi
        sta gr_hi
        jsr rd_mix
        lda #NLEV               ; the colours of any of the built-in levels
        jsr rd_n
        tax
        lda pal_lvl,x
        sta lv_pal
        ldx #0                  ; all wall
        lda #T_WALL
-       sta map,x
        sta map+256,x
        sta map+512,x
        sta map+768,x
        inx
        bne -
        stz rdoors
        ldx #8
-       jsr _room
        dex
        bpl -
        jsr _ways
        lda p_lvl
        beq +
        tax
        jsr _place
        lda #T_STUP
        jsr rd_put
+       ldx p_lvl
        inx
        cpx #NLEV
        beq +
        jsr _place
        lda #T_STDN
        jsr rd_put
+       lda #3                  ; a fountain on 2 levels of 3, a shrine on 1 of 2
        jsr rd_n
        beq +
        lda #T_FOUNT
        jsr _inwall
+       jsr rd_rand
        bmi +
        lda #T_SHRINE
        jsr _inwall
+       jsr _things
        jmp _mask

_place  lda px,x
        sta gx
        lda py,x
        sta gy
        rts

; room X
_room   txa
        sta rm_l,x
        ldy p_lvl
        cmp pc,y
        beq _stair
        iny
        cmp pc,y
        beq _stair
        lda #6
        jsr rd_n
        beq _small
        lda #4                  ; 3-6 wide, 3-5 high
        jsr rd_n
        clc
        adc #3
        sta rm_w,x
        lda #8
        sec
        sbc rm_w,x
        jsr rd_n
        sec
        adc cell_x,x
        sta rm_x,x
        lda #3
        jsr rd_n
        clc
        adc #3
        sta rm_h,x
        lda #7
        sec
        sbc rm_h,x
        jsr rd_n
        clc
        adc #2
        adc cell_y,x
        sta rm_y,x
        bra _dig
_small  lda #1                  ; only a crossing
        sta rm_w,x
        sta rm_h,x
        lda #7
        jsr rd_n
        sec
        adc cell_x,x
        sta rm_x,x
        lda #5
        jsr rd_n
        clc
        adc #2
        adc cell_y,x
        sta rm_y,x
        bra _dig
_stair  lda py,y                ; right below the stairs Y
        inc a
        sta rm_y,x
        lda cell_y,x            ; 3 high or more, down to line 7 of the cell
        clc
        adc #6
        sec
        sbc rm_y,x
        jsr rd_n
        clc
        adc #3
        sta rm_h,x
        lda #4
        jsr rd_n
        clc
        adc #3
        sta rm_w,x
        jsr rd_n                ; the stairs anywhere along it
        sta rn
        lda px,y                ; but inside the cell
        sec
        sbc cell_x,x
        dec a
        cmp rn
        bcs +
        sta rn
+       lda px,y
        sec
        sbc rn
        sta rm_x,x
        lda cell_x,x
        inc a
        clc
        adc #7
        sec
        sbc rm_w,x
        cmp rm_x,x
        bcs _dig
        sta rm_x,x
_dig    lda rm_y,x
        sta gy
        ldy rm_h,x
_y      lda rm_x,x
        sta gx
        lda rm_w,x
        sta rn
-       jsr rd_floor
        inc gx
        dec rn
        bne -
        inc gy
        dey
        bne _y
        lda rm_w,x              ; a pillar in a big one
        cmp #5
        bcc +
        lda rm_h,x
        cmp #5
        bcc +
        lda rm_x,x
        inc a
        inc a
        sta gx
        lda rm_y,x
        inc a
        inc a
        sta gy
        lda #T_WALL
        jmp rd_put
+       rts

; the corridors
_ways   ldx #11
-       txa
        sta eo,x
        dex
        bpl -
        ldx #11                 ; shuffle
-       txa
        inc a
        jsr rd_n
        tay
        lda eo,x
        pha
        lda eo,y
        sta eo,x
        pla
        sta eo,y
        dex
        bne -
        stz ei
_edge   ldx ei
        ldy eo,x
        ldx edge_a,y
        stx ea
        lda edge_b,y
        sta eb
        tay
        stz eloop
        lda rm_l,x
        cmp rm_l,y
        bne _join
        inc eloop
        lda #3
        jsr rd_n
        beq _dig2
        bra _nexte
_join   sta rn                  ; b's label becomes a's everywhere
        lda rm_l,y
        ldx #8
-       cmp rm_l,x
        bne +
        pha
        lda rn
        sta rm_l,x
        pla
+       dex
        bpl -
_dig2   ldx ei
        lda eo,x
        cmp #6
        ldx ea
        ldy eb
        bcs _down
        jsr _right
        bra _nexte
_down   jsr _below
_nexte  inc ei
        lda ei
        cmp #12
        bne _edge
        rts

; from room X to the room Y on its right: along, up or down between the
; cells, and along
_right  lda rm_h,x
        jsr rd_n
        clc
        adc rm_y,x
        sta gy
        lda rm_x,x
        clc
        adc rm_w,x
        sta gx
        lda cell_x,y
        dec a
        sta eend
        lda rm_h,y
        jsr rd_n
        clc
        adc rm_y,y
        sta eto
        jsr rd_floor
        jsr _door1
        inc gx
-       jsr rd_floor
        lda gx
        cmp eend
        beq +
        inc gx
        bra -
+
-       lda gy
        cmp eto
        beq _r2
        bcc +
        dec gy
        dec gy
+       inc gy
        jsr rd_floor
        bra -
_r2     inc gx
        jsr rd_floor
        lda gx
        inc a
        cmp rm_x,y
        bne _r2
        jmp _door2

; the same downwards
_below  lda rm_w,x
        jsr rd_n
        clc
        adc rm_x,x
        sta gx
        lda rm_y,x
        clc
        adc rm_h,x
        sta gy
        lda cell_y,y
        dec a
        sta eend
_bx     lda rm_w,y              ; not through the stairs above room Y
        jsr rd_n
        clc
        adc rm_x,y
        sta eto
        ldx p_lvl
        jsr _hits
        beq _bx
        inx
        jsr _hits
        beq _bx
        jsr rd_floor
        jsr _door1
        inc gy
-       jsr rd_floor
        lda gy
        cmp eend
        beq +
        inc gy
        bra -
+
-       lda gx
        cmp eto
        beq _b2
        bcc +
        dec gx
        dec gx
+       inc gx
        jsr rd_floor
        bra -
_b2     inc gy
        jsr rd_floor
        lda gy
        inc a
        cmp rm_y,y
        bne _b2
        bra _door2
_hits   tya                     ; Z set: column eto has stairs X above room Y
        cmp pc,x
        bne +
        lda eto
        cmp px,x
+       rts

; at a corridor's ends, gx, gy: a door, or a false wall if there is another way
_door1  lda eloop
        beq _door2
        lda #3
        jsr rd_n
        bne _door2
        lda #T_FAKE
        jmp rd_put
_door2  lda rdoors
        cmp #RD_DOORS
        bcs +
        lda #3
        jsr rd_n
        bne +
        inc rdoors
        lda #T_DOORC
        jmp rd_put
+       rts

; A = fountain or shrine, somewhere in the wall of a room
_inwall sta rcount
        lda #40
        sta rtry
_try    dec rtry
        beq _r
        lda #9
        jsr rd_n
        tax
        lda rm_w,x
        cmp #3
        bcc _try
        jsr rd_n
        clc
        adc rm_x,x
        sta gx
        lda rm_h,x
        jsr rd_n
        clc
        adc rm_y,x
        sta gy
        jsr rd_rand
        asl a
        bcc _side
        asl a
        lda rm_y,x
        dec a
        bcc +
        lda rm_y,x
        adc rm_h,x              ; (C = 1)
        dec a
+       sta gy
        bra _is
_side   asl a
        lda rm_x,x
        dec a
        bcc +
        lda rm_x,x
        adc rm_w,x
        dec a
+       sta gx
_is     jsr rd_get
        cmp #T_WALL
        bne _try
        lda rcount
        jmp rd_put
_r      rts

; ---------------------------------------------------------------------------
; a free square in a room, marked as taken: C=0; or C=1 if there is none
_spot   lda #0                  ; 256 tries
        sta rtry
_s      dec rtry
        beq _full
        ldx ronly
        bpl +
        lda #9
        jsr rd_n
        tax
        cpx rnot
        beq _s
+       lda rm_w,x
        cmp #3
        bcc _s
        jsr rd_n
        clc
        adc rm_x,x
        sta gx
        lda rm_h,x
        jsr rd_n
        clc
        adc rm_y,x
        sta gy
        jsr rd_get
        cmp #T_FLOOR
        bne _s
        lda #$80
        jsr rd_put
        clc
        rts
_full   sec
        rts

; A = item or monster: on the list, at the square rd_put wrote last
_add    ldx rlist
        sta LEVBUF,x
        lda gpx
        sta LEVBUF+1,x
        lda gpy
        sta LEVBUF+2,x
        inx
        inx
        inx
        stx rlist
        ldx rcount
        inc LEVBUF,x
        rts

_item   pha                     ; A = item, on a square of its own
        jsr _spot
        pla
        bcc _add
        rts

_things stz LEVBUF
        stz rcount
        lda #1
        sta rlist
        lda #$ff
        sta ronly
        sta rnot
        lda p_lvl
        cmp #NLEV-1
        bne +
        lda pc + NLEV
        sta ronly
        lda #RI_HEART
        jsr _item
        lda #$ff
        sta ronly
+       jsr rd_rand             ; food, water, light, healing, and something else
        cmp #128
        lda #RI_APPLE
        bcc +
        lda #RI_BREAD
+       jsr _item
        lda #RI_WATER
        jsr _item
        lda #RI_TORCH
        jsr _item
        lda #RI_RED
        jsr _item
        jsr _extra
        jsr _item
        jsr _spot               ; and a chest
        bcs +
        lda #RI_CHEST
        jsr _add
        jsr rd_rand
        asl a
        lda p_lvl
        rol a
        tax
        lda rd_gear,x
        ora #$80
        jsr _add
        jsr _extra
        ora #$80
        jsr _add
+
        ldx rlist               ; monsters, not in the room the party comes into
        stx rcount
        stz LEVBUF,x
        inc rlist
        ldx p_lvl
        lda pc,x
        sta rnot
        lda #4
        jsr rd_n
        clc
        adc #9
        sta rn
        lda p_lvl
        cmp #NLEV-1
        bne _mon
        lda pc + NLEV           ; the Heartstone's guards
        sta ronly
        lda rd_mon + RD_NMON - 1
        jsr _item
        lda rd_mon + RD_NMON - 2
        jsr _item
        lda #$ff
        sta ronly
_mon    lda #RD_KINDS
        jsr rd_n
        ldx p_lvl
        clc
        adc rd_mbase,x
        tax
        lda rd_mon,x
        jsr _item
        dec rn
        bne _mon
        rts
_extra  lda #4
        jsr rd_n
        tax
        lda _extras,x
        rts
_extras .byte RI_BLUE, RI_BLUE, RI_RED, RI_BREAD

; lvmask: the squares that are open or next to an open one (bit 6 marks them;
; then that and _spot's marks are cleared)
_mask   lda #<(map - 1)         ; ptr1: up and to the left of ptr0
        sta ptr1
        lda #>(map - 1)
        sta ptr1+1
        lda #<(map + 32)
        sta ptr0
        lda #>(map + 32)
        sta ptr0+1
_c      lda (ptr0)
        and #$0f
        cmp #T_WALL
        beq _wall
        ldx #8
-       ldy _around,x
        lda (ptr1),y
        ora #$40
        sta (ptr1),y
        dex
        bpl -
_wall   inc ptr1
        bne +
        inc ptr1+1
+       inc ptr0
        bne _c
        inc ptr0+1
        lda ptr0+1
        cmp #>(map + 1024)
        bne _c
        lda #>map               ; (ptr0 low is 0)
        sta ptr0+1
        ldx #0
_m      ldy #0
-       lda (ptr0),y
        asl a
        asl a
        rol lvmask,x
        lda (ptr0),y
        and #$3f
        sta (ptr0),y
        iny
        cpy #8
        bne -
        lda ptr0
        clc
        adc #8
        sta ptr0
        bcc +
        inc ptr0+1
+       inx
        bpl _m
        lda #<LEVBUF
        sta ptr0
        lda #>LEVBUF
        sta ptr0+1
        rts
_around .byte 0, 1, 2, 32, 33, 34, 64, 65, 66

; ---------------------------------------------------------------------------
; A/Y = where the explored bits of level X are in the save
lvx_at  lda rd_on
        bne +
        ldy lvx_hi,x
        lda lvx_lo,x
        rts
+       txa                     ; 128 bytes a level
        lsr a
        tay
        lda #0
        ror a
        adc #<RD_EXPL           ; (C = 0)
        pha
        tya
        adc #>RD_EXPL
        tay
        pla
        rts

; ---------------------------------------------------------------------------
; the file DDUNLOCK on the SD card: the Heartstone has been taken once
rd_check                        ; is it there?
        .if TRYLEVEL
        lda #1                  ; (build.ps1 -Level: always open)
        sta rd_open
        .endif
        lda #SAVE_BANK
        sta RAM_BANK
        stz $a000
        lda #ul_nlen - 2
        ldx #<(ul_name + 2)
        ldy #>(ul_name + 2)
        jsr SETNAM
        jsr load_hdrless
        lda #SAVE_BANK
        sta RAM_BANK
        lda $a000
        cmp #$a5
        bne +
        lda #1
        sta rd_open
+       lda #MAIN_BANK
        sta RAM_BANK
        rts

rd_unlock
        lda #1
        sta rd_open
        lda #SAVE_BANK
        sta RAM_BANK
        lda #$a5
        sta $a000
        sta $a001
        lda #ul_nlen
        ldx #<ul_name
        ldy #>ul_name
        jsr SETNAM
        lda #1
        ldx #8
        ldy #1
        jsr SETLFS
        lda #<$a000
        sta ptr0
        lda #>$a000
        sta ptr0+1
        lda #ptr0
        ldx #<$a002
        ldy #>$a002
        jsr BSAVE
        lda #MAIN_BANK
        sta RAM_BANK
        rts
        .enc "none"
ul_name .text "@:DDUNLOCK"
ul_nlen = * - ul_name
        .enc "game"
