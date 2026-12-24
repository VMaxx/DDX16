; ===========================================================================
;  LEVEL - levels are copied from banked RAM on the way in
; ===========================================================================
; Only the current level's map is in memory. A level that has been visited
; keeps two things in the saved state: its explored bits (lv_expl, 128 bytes)
; and the state of its doors (lv_door, one byte per door or gate cell, in map
; order). Door cells only ever change into other door cells, so the order
; stays the same and the original map from disk can be brought up to date.
; Objects and monsters stay in the shared tables; a level's own are added
; from its file the first time the party arrives.

set_level
        lda #>map
        sta levbase
        rts

; load level p_lvl from disk and bring it up to date (call stash_level for
; the old level first)
enter_level
        jsr sfx_off
        jsr set_level
        lda rd_on
        beq +
        jsr rd_level            ; (random.asm)
        bra ++
+       ldx p_lvl
        lda pal_lvl,x
        sta lv_pal
        jsr load_level_file
        jsr unpack_level
+       ldx p_lvl
        lda lv_seen,x
        bne _old
        lda #1
        sta lv_seen,x
        jsr seed_level
        jmp _done
_old    jsr restore_level
_done   jsr boss_level          ; (boss.asm)
        jsr set_levers
        jsr list_monsters
        lda #1
        sta mmforce
        sta redraw
        sta hudd
        lda frame
        sta lastframe
        rts

; level p_lvl from banked RAM to LEVBUF (gen\datadir.asm says where)
load_level_file
        ldx p_lvl
        lda lvf_bank,x
        sta fl_bank
        lda lvf_lo,x
        sta FL_FL
        lda lvf_hi,x
        sta FL_FL+1
        lda lvf_nlo,x
        sta fl_cnt
        lda lvf_nhi,x
        sta fl_cnt+1
        lda #<LEVBUF
        sta FL_RAM
        lda #>LEVBUF
        sta FL_RAM+1
        jmp fl_read

; LEVBUF -> map and lvmask; leaves ptr0 at the object list
unpack_level
        lda #<LEVBUF
        sta ptr0
        lda #>LEVBUF
        sta ptr0+1
        lda #<map
        sta ptr1
        lda #>map
        sta ptr1+1
        jsr rle_unpack
        lda #<lvmask
        sta ptr1
        lda #>lvmask
        sta ptr1+1

; (count, value) pairs from ptr0 to ptr1, count 0 ends
rle_unpack
_rle    ldy #0
        lda (ptr0),y            ; count
        beq _end
        tax
        iny
        lda (ptr0),y            ; value
        dey
-       sta (ptr1),y
        iny
        dex
        bne -
        tya                     ; advance destination by count
        clc
        adc ptr1
        sta ptr1
        bcc +
        inc ptr1+1
+       lda #2
        jsr adv_ptr0
        jmp _rle
_end    lda #1                  ; past the 0
        jmp adv_ptr0

adv_ptr0
        clc
        adc ptr0
        sta ptr0
        bcc +
        inc ptr0+1
+       rts

; first visit: add the level's objects and monsters to the free slots
seed_level
        ldy #0
        lda (ptr0),y
        sta tmp0                ; object count
        lda #1
        jsr adv_ptr0
_obj    lda tmp0
        beq _mons
        ldx #NOBJ-1
-       lda o_type,x
        beq +
        dex
        cpx #$ff
        bne -
        beq _nexto              ; table full: leave it out
+       ldy #0
        lda (ptr0),y            ; type; bit 7: inside a chest (hidden),
        and #$3f                ; bits 7+6: a chest's lock (type = its key)
        sta o_type,x
        lda (ptr0),y
        and #$c0
        ora p_lvl               ; hidden objects are on "level" p_lvl+$80/$c0,
        sta o_lvl,x             ; so nothing that looks for this level sees them
        iny
        lda (ptr0),y
        sta o_x,x
        iny
        lda (ptr0),y
        sta o_y,x
_nexto  lda #3
        jsr adv_ptr0
        dec tmp0
        jmp _obj
_mons   ldy #0
        lda (ptr0),y
        sta tmp0                ; monster count
        lda #1
        jsr adv_ptr0
_mon    lda tmp0
        beq _end
        ldx #NMON-1
-       lda m_type,x
        beq +
        dex
        cpx #$ff
        bne -
        beq _nextm
+       ldy #0
        lda (ptr0),y
        sta m_type,x
        tay
        lda mt_hp,y
        sta m_hp,x
        ldy #1
        lda (ptr0),y
        sta m_x,x
        iny
        lda (ptr0),y
        sta m_y,x
        lda p_lvl
        sta m_lvl,x
        lda #60
        sta m_timer,x
        lda #0
        sta m_flash,x
_nextm  lda #3
        jsr adv_ptr0
        dec tmp0
        jmp _mon
_end    rts

; ptr0 = map, ptr1 = the level's explored bits, cp = its door states
lvl_ptrs
        lda #<map
        sta ptr0
        lda #>map
        sta ptr0+1
        ldx p_lvl
        jsr lvx_at
        sta ptr1
        sty ptr1+1
        lda #<lv_door
        sta cp
        lda #>lv_door
        sta cp+1
        ldx p_lvl               ; + p_lvl * MAXDOOR
        beq +
-       lda cp
        clc
        adc #MAXDOOR
        sta cp
        bcc *+4
        inc cp+1
        dex
        bne -
+       lda #0
        sta tmp2                ; explored bits collected / left
        sta mski                ; next lvmask byte
        rts

; remember the current level's doors and the explored bits of its seeable
; cells (lvmask)
stash_level
        jsr lvl_ptrs
_cell   ldy #0
        lda ptr0                ; every 8 cells: the next 8 mask bits
        and #7
        bne +
        ldx mski
        lda lvmask,x
        sta tmp5
        inc mski
+       lda (ptr0),y
        sta tmp4
        and #$0f
        tax
        lda doortype,x
        beq +
        lda tmp4
        and #$7f
        sta (cp),y
        inc cp
        bne +
        inc cp+1
+       asl tmp5                ; seeable?
        bcc _skip
        lda tmp4
        asl a                   ; C = explored
        rol tmp3
        inc tmp2
        lda tmp2
        cmp #8
        bne _skip
        lda tmp3
        sta (ptr1),y
        inc ptr1
        bne *+4
        inc ptr1+1
        lda #0
        sta tmp2
_skip   inc ptr0
        bne _cell
        inc ptr0+1
        lda ptr0+1
        cmp #>(map+1024)
        bne _cell
        lda tmp2                ; the last few bits
        beq _end
-       asl tmp3
        inc tmp2
        lda tmp2
        cmp #8
        bne -
        lda tmp3
        ldy #0
        sta (ptr1),y
_end    rts

; after unpack_level on a visited level: put the doors and explored bits back
restore_level
        jsr lvl_ptrs
_cell   ldy #0
        lda ptr0
        and #7
        bne +
        ldx mski
        lda lvmask,x
        sta tmp5
        inc mski
+       lda (ptr0),y
        and #$0f
        tax
        lda doortype,x
        beq +
        lda (cp),y
        sta (ptr0),y
        inc cp
        bne +
        inc cp+1
+       asl tmp5                ; seeable?
        bcc _skip
        lda tmp2                ; bits left in tmp3
        bne +
        lda (ptr1),y
        sta tmp3
        inc ptr1
        bne *+4
        inc ptr1+1
        lda #8
+       sec
        sbc #1
        sta tmp2
        asl tmp3
        bcc _skip
        lda (ptr0),y
        ora #F_EXPL
        sta (ptr0),y
_skip   inc ptr0
        bne _cell
        inc ptr0+1
        lda ptr0+1
        cmp #>(map+1024)
        bne _cell
        rts

; X/Y = end of the save: after the deepest visited level's explored bits
save_end
        ldx #NLEV-1
-       lda lv_seen,x
        bne +
        dex
        bpl -
        ldx #0
+       inx
        jsr lvx_at
        tax
        rts

; Z clear if the cell vx,vy can be seen (its lvmask bit is set)
seeable lda vy
        asl a
        asl a
        sta tmp6
        lda vx
        lsr a
        lsr a
        lsr a
        ora tmp6
        tax
        lda vx
        and #7
        tay
        lda lvmask,x
        and bitmsb,y
        rts
bitmsb  .byte $80, $40, $20, $10, $08, $04, $02, $01

; the level's wall and floor colours: palette entries 1 and 2 of all 16
; palettes (x16.asm)
