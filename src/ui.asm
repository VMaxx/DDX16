; ===========================================================================
;  UI - text, HUD, message log, screens, inventory, disk, sound
; ===========================================================================

; ---------------------------------------------------------------------------
; low level text output on screen page scrhi at (prow,pcol) in pcolor
setpos  ldx prow
        lda row40_lo,x
        clc
        adc pcol
        sta scrptr
        sta colptr
        lda row40_hi,x
        adc #0
        pha
        clc
        adc scrhi
        sta scrptr+1
        pla
        clc
        adc #>COLRAM
        sta colptr+1
        rts

; A/Y = null-terminated string
print   sta sptr
        sty sptr+1
        jsr setpos
        ldy #0
_c      lda (sptr),y
        beq _e
        cmp #31                 ; ~ : a space that swaps cyan and green
        bne _p
        lda pcolor
        eor #3 ^ 13
        sta pcolor
        lda #32
_p      sta (scrptr),y
        lda pcolor
        sta (colptr),y
        iny
        bne _c
_e      tya
        clc
        adc pcol
        sta pcol
        rts

; print at row X, col Y: string follows in ptr (A/Y after setting prow/pcol)
putch   pha
        jsr setpos
        pla
        ldy #0
        sta (scrptr),y
        lda pcolor
        sta (colptr),y
        inc pcol
        rts

; A = 0..255, printed as 3 characters, right aligned
putnum3 sta pnum
        lda #0
        sta pflag
        ldx #0
        lda pnum
-       cmp #100
        bcc +
        sbc #100
        inx
        bne -
+       sta pnum
        txa
        jsr _dig
        ldx #0
        lda pnum
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       sta pnum
        txa
        jsr _dig
        lda pnum
        ora #$30
        jmp putch
_dig    bne +
        ldx pflag
        bne +
        lda #32
        jmp putch
+       inc pflag
        ora #$30
        jmp putch

; print n spaces (A = count)
spaces  sta tmp3
-       lda #32
        jsr putch
        dec tmp3
        bne -
        rts

; bar of X characters for value A (0..255) using glyphs 70..78
bar     stx tmp3
        sta mul_a
        txa
        asl
        asl
        asl
        sta mul_b
        lda mul_a
        jsr mulhi
        sta tmp2
-       lda tmp2
        cmp #8
        bcc +
        sbc #8
        sta tmp2
        lda #78
        bne ++
+       clc
        adc #70
        ldx #0
        stx tmp2
+       jsr putch
        dec tmp3
        bne -
        rts

; ---------------------------------------------------------------------------
; message line buffer
mb_clear
        lda #0
        sta mblen
        lda #32
        ldx #39
-       sta msgbuf,x
        dex
        bpl -
        rts

mb_str  sta sptr
        sty sptr+1
        ldy #0
-       lda (sptr),y
        beq +
        jsr mb_char
        iny
        bne -
+       rts

mb_char ldx mblen
        cpx #40
        bcs +
        sta msgbuf,x
        inc mblen
+       rts

mb_num  ldy #0
        sty mbf
        ldx #0
-       cmp #100
        bcc +
        sbc #100
        inx
        bne -
+       pha
        txa
        jsr _dig
        pla
        ldx #0
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       pha
        txa
        jsr _dig
        pla
        ora #$30
        jmp mb_char
_dig    bne +
        ldy mbf
        bne +
        rts
+       inc mbf
        ora #$30
        jmp mb_char

mb_hero txa
        asl
        sta mbt
        asl
        clc
        adc mbt
        tay
        lda #6
        sta mbc
-       lda hname,y
        cmp #32
        beq +
        jsr mb_char
        iny
        dec mbc
        bne -
+       rts

mb_monname
        tax
        lda mt_nlo,x
        ldy mt_nhi,x
        jmp mb_str

mb_itemname
        tax
        lda it_nlo,x
        ldy it_nhi,x
        jmp mb_str

; scroll the 3-line log (rows 22-24 of the game screen) and add msgbuf
msg_push
        ldx #39
-       lda SCREEN+920,x
        sta SCREEN+880,x
        lda SCREEN+960,x
        sta SCREEN+920,x
        lda msgbuf,x
        sta SCREEN+960,x
        dex
        bpl -
        lda fullscreen
        bne +
        ldx #39
-       lda COLRAM+920,x
        sta COLRAM+880,x
        lda COLRAM+960,x
        sta COLRAM+920,x
        lda msgcolor
        sta COLRAM+960,x
        dex
        bpl -
+       lda #15
        sta msgcolor
        rts

; A/Y = string: one-line message
msg     pha
        tya
        pha
        jsr mb_clear
        pla
        tay
        pla
        jsr mb_str
        jmp msg_push

; ---------------------------------------------------------------------------
; screens
game_screen
        lda #0
        sta fullscreen
        lda #>SCREEN
        sta scrhi
        lda #$bc
        ldx #0
-       sta SCREEN,x
        sta SCREEN+256,x
        inx
        bne -
        ldx #127
-       sta SCREEN+512,x
        dex
        bpl -
        lda #0
        ldx #39
-       sta SCREEN+640,x
        dex
        bpl -
        ldx #159
-       lda #32
        sta SCREEN+680,x
        sta SCREEN+840,x
        lda #15
        sta COLRAM+680,x
        sta COLRAM+840,x
        dex
        cpx #$ff
        bne -
        lda #15
        sta msgcolor
        lda #1
        sta mmforce
        rts

; back to the game screen after a full-screen page
resume_screen
        lda #0
        sta fullscreen
        lda #>SCREEN
        sta scrhi
        ldx #159
        lda #15
-       sta COLRAM+680,x
        sta COLRAM+840,x
        dex
        cpx #$ff
        bne -
        lda #0
        jsr kbflush
        lda #1
        sta redraw
        sta hudd
        sta mmforce
        lda frame
        sta lastframe
        rts

; full-screen text page on SCREEN2
full_on lda #1
        sta fullscreen
        lda #>SCREEN2
        sta scrhi
        ldx #0
-       lda #32
        sta SCREEN2,x
        sta SCREEN2+256,x
        sta SCREEN2+512,x
        sta SCREEN2+744,x
        lda #15
        sta COLRAM,x
        sta COLRAM+256,x
        sta COLRAM+512,x
        sta COLRAM+744,x
        inx
        bne -
        rts

; print helper: X = row, Y = col, A = colour, then string pointer in ptr1
pat     stx prow
        sty pcol
        sta pcolor
        lda ptr1
        ldy ptr1+1
        jmp print

; draw a table of lines: ptr0 -> [row, col, colour, string..0]* , $ff
draw_page
        ldy #0
        lda (ptr0),y
        cmp #$ff
        bne +
        rts
+       sta prow
        iny
        lda (ptr0),y
        sta pcol
        iny
        lda (ptr0),y
        sta pcolor
        lda ptr0
        clc
        adc #3
        sta ptr0
        bcc +
        inc ptr0+1
+       lda ptr0
        ldy ptr0+1
        jsr print
        ; advance past the string
        ldy #0
-       lda (ptr0),y
        beq +
        iny
        bne -
+       iny
        tya
        clc
        adc ptr0
        sta ptr0
        bcc draw_page
        inc ptr0+1
        jmp draw_page

waitkey lda #0
        jsr kbflush
        jsr joy_wait_release    ; a held fire button is not a new press
getkey  jsr getin
        beq getkey
        rts

; ---------------------------------------------------------------------------
; SNES controller in port 1, read as keys. Directions, L and R repeat while
; held, the other buttons do not. The inventory has its own meanings (inv_from).
JOY_DELAY = 20                  ; frames before the first repeat
JOY_RATE  = STEP_TIME                  ; frames between repeats
KEY_ALL   = $01                 ; all ready heroes attack

getin   jsr GETIN               ; A = key or 0 (Z set when none)
        bne +
        jsr joykey
+       rts

joykey  jsr joyread
        lda jbtnlast            ; forget the buttons let go
        and jbtn
        sta jbtnlast
        eor jbtn                ; newly pressed ones
        beq _move
        ldx #$ff
-       inx
        asl a
        bcc -
        lda btnbit,x            ; one at a time, the next call finds the others
        tsb jbtnlast
        lda btnchar,x
        rts
_move   lda jmove
        bne +
        sta joylast             ; released
        rts
+       cmp joylast
        beq _held
        sta joylast             ; new press
        lda frame
        clc
        adc #JOY_DELAY
        sta joynext
        bra _emit
_held   lda frame
        sec
        sbc joynext
        bmi _none               ; not time yet
        lda frame
        clc
        adc #JOY_RATE
        sta joynext
_emit   ldx #5
-       lda joylast
        and movbit,x
        bne +
        dex
        bpl -
_none   lda #0
        rts
+       lda movchar,x
        rts
btnbit  .byte $80, $40, $20, $10, $08, $04
btnchar .byte $20, $47, $48, $49, KEY_ALL, $52  ; B use, Y get, SELECT help,
                                ; START inventory, A attack, X rest
movbit  .byte $10, $20, $01, $02, $04, $08
movchar .byte $44, $41, $45, $51, $53, $57      ; R, L, right, left, down, up

joy_wait_release                ; wait until the controller is let go
-       jsr joyread
        ora jbtn
        bne -
        sta joylast             ; next push counts as a new press
        sta jbtnlast
        rts

joylast .byte 0
jbtnlast .byte 0
joynext .byte 0

; ---------------------------------------------------------------------------
; title screen
title
        jsr full_on
        jsr sfx_off
        lda #<page_title
        sta ptr0
        lda #>page_title
        sta ptr0+1
        jsr draw_page
        lda rd_open
        beq +
        lda #<s_random
        sta ptr1
        lda #>s_random
        sta ptr1+1
        ldx #23
        ldy #11
        lda #7
        jsr pat
+       lda #0
        jsr kbflush
        jsr joy_wait_release
-       jsr getin
        beq -
        cmp #$20
        beq _new
        cmp #$52
        bne +
        ldx rd_open
        bne _random
+
        cmp #$4c
        beq _load
        cmp #$48
        bne -
        jsr help_page
        jmp title
_random lda #1
        sta rd_on
        jsr new_game
        jsr rd_new
        bra +
_new    lda frame
        eor rngA
        sta rngA
        stz rd_on
        jsr new_game
+       jsr game_screen
        lda #<s_welcome
        ldy #>s_welcome
        jsr msg
        lda #<s_welcome2
        ldy #>s_welcome2
        jsr msg
        jmp start_game
_load   stz rd_on
        jsr new_game
        jsr game_screen
        jsr do_load
        bcs +
        jmp start_game
+       jsr waitkey
        jmp title

help_screen
        jsr help_page
        jmp resume_screen

help_page
        jsr full_on
        lda #<page_help
        sta ptr0
        lda #>page_help
        sta ptr0+1
        jsr draw_page
        jmp waitkey

game_over
        jsr full_on
        stz VIC+$20             ; the last hit's border flash ends here
        stz flash_t
        lda #MUS_DEAD
        jsr music_start         ; funeral march, once
        lda #<page_dead
        sta ptr0
        lda #>page_dead
        sta ptr0+1
        jsr draw_page
        jsr waitkey
-       cmp #$20
        beq +
        jsr getkey
        jmp -
+       jsr music_stop
        ldx #$ff
        txs
        jmp title

win_game
        jsr full_on
        lda #MUS_WIN
        jsr music_start         ; victory music, once
        lda #<page_win
        sta ptr0
        lda #>page_win
        sta ptr0+1
        jsr draw_page
        lda rd_on               ; the random dungeons are open now
        bne +
        lda #<page_open
        sta ptr0
        lda #>page_open
        sta ptr0+1
        jsr draw_page
        jsr rd_unlock
+
        jsr waitkey
-       cmp #$20
        beq +
        jsr getkey
        jmp -
+       jsr music_stop
        ldx #$ff
        txs
        jmp title

; ---------------------------------------------------------------------------
; HUD (rows 17-21)
draw_hud
        lda #0
        sta hudd
        lda #>SCREEN
        sta scrhi
        lda #17
        sta prow
        lda #0
        sta pcol
        lda #8
        sta pcolor
        lda #6                  ; F
        jsr putch
        lda p_food
        ldx #5
        jsr bar
        lda #14
        sta pcolor
        lda #32
        jsr putch
        lda #23                 ; W
        jsr putch
        lda p_water
        ldx #5
        jsr bar
        lda #7
        sta pcolor
        lda #32
        jsr putch
        lda #12                 ; L
        jsr putch
        lda p_light
        ldx #3
        jsr bar
        lda #15
        sta pcolor
        lda #<s_face
        ldy #>s_face
        jsr print
        ldx p_dir
        lda compass,x
        jsr putch
        lda #<s_depth
        ldy #>s_depth
        jsr print
        ldx p_lvl               ; level number, 1 or 2 digits
        inx
        txa
        ldx #$30
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       pha
        cpx #$30
        beq +
        txa
        jsr putch
+       pla
        clc
        adc #$30
        jsr putch
        lda #32
        jsr putch
        lda #4
        sta pcolor
        lda p_caster
        clc
        adc #$31
        jsr putch
        lda #58                 ; ':'
        jsr putch
        lda #10
        sta pcolor
        ldx #0
-       stx tmp4
        lda runes,x
        beq +
        clc
        adc #63
        bne ++
+       lda #46                 ; '.'
+       jsr putch
        ldx tmp4
        inx
        cpx #3
        bne -
        lda #32
        jsr putch
        lda #13
        sta pcolor
        lda resting
        beq +
        lda #<s_tagrest
        ldy #>s_tagrest
        jmp _tag
+       lda p_ward
        beq +
        lda #<s_tagward
        ldy #>s_tagward
        jmp _tag
+       lda #<s_tagnone
        ldy #>s_tagnone
_tag    jsr print
        ; heroes
        lda #0
        sta curhero
_hl     lda curhero
        clc
        adc #18
        sta prow
        lda #0
        sta pcol
        ldx curhero
        lda #5
        ldy h_cool,x
        beq +
        lda #12
+       ldy h_hp,x
        bne +
        lda #2
+       sta pcolor
        txa
        clc
        adc #$31
        jsr putch
        lda #32
        jsr putch
        ldx curhero
        lda #1
        ldy h_flash,x
        beq +
        lda #2
+       ldy h_hp,x
        bne +
        lda #11
+       cpx p_caster
        bne +
        cmp #1
        bne +
        lda #13
+       sta pcolor
        txa
        asl
        sta tmp4
        asl
        clc
        adc tmp4
        tax
        lda #6
        sta tmp5
-       lda hname,x
        stx tmp4
        jsr putch
        ldx tmp4
        inx
        dec tmp5
        bne -
        lda #32
        jsr putch
        lda #15
        sta pcolor
        lda #<s_hp
        ldy #>s_hp
        jsr print
        ldx curhero
        lda h_pois,x            ; green while poisoned
        beq +
        lda #5
        sta pcolor
+       lda h_hp,x
        jsr putnum3
        lda #15
        sta pcolor
        lda #47                 ; '/'
        jsr putch
        ldx curhero
        lda h_maxhp,x
        jsr putnum3
        lda #<s_st
        ldy #>s_st
        jsr print
        ldx curhero
        lda h_st,x
        jsr putnum3
        lda #<s_mp
        ldy #>s_mp
        jsr print
        ldx curhero
        lda h_mp,x
        jsr putnum3
        lda #32
        jsr putch
        lda #9
        jsr spaces
        lda #31
        sta pcol
        lda #7
        sta pcolor
        ldx curhero
        ldy h_weapon,x
        lda it_nlo,y
        pha
        lda it_nhi,y
        tay
        pla
        jsr print
        inc curhero
        lda curhero
        cmp #4
        beq +
        jmp _hl
+       rts

; ---------------------------------------------------------------------------
; inventory page (game is paused)
inventory
        lda #0
        sta invsel
_redraw jsr inv_draw
_wait   jsr GETIN
        bne +
        jsr joykey              ; controller
        beq _wait
        ldx #NINVPAD-1
-       cmp inv_from,x
        beq _pad
        dex
        bpl -
        bra _wait
_pad    lda inv_to,x
+       cmp #$57
        beq _up
        cmp #$91
        beq _up
        cmp #$53
        beq _dn
        cmp #$11
        beq _dn
        cmp #$55
        beq _use
        cmp #$45
        beq _equip
        cmp #$44
        beq _drop
        cmp #$54
        beq _take
        cmp #$47
        beq _take
        cmp #$49
        beq _exit
        cmp #$5f
        beq _exit
        cmp #$0d
        beq _exit
        jmp _wait
_up     lda invsel              ; past either end: on to the other one
        bne +
        lda #PACKN
+       dec a
        bra _sel
_dn     lda invsel
        inc a
        cmp #PACKN
        bcc _sel
        lda #0
_sel    sta invsel
        jmp _redraw
_use    jsr inv_use
        jmp _redraw
_equip  jsr inv_equip
        jmp _redraw
_drop   jsr inv_drop
        jmp _redraw
_take   jsr do_get
        jmp _redraw
_exit   jmp resume_screen
; what joykey returns -> inventory key: up, down, B use, A equip, X drop,
; Y take, START exit
inv_from .byte $57, $53, $20, KEY_ALL, $52, $47, $49
NINVPAD = * - inv_from
inv_to  .byte $57, $53, $55, $45, $44, $54, $49

inv_prompt                      ; A/Y string on row 24
        sta tmp0
        sty tmp1
        lda #24
        sta prow
        lda #0
        sta pcol
        lda #40
        jsr spaces
        lda #0
        sta pcol
        lda #7
        sta pcolor
        lda tmp0
        ldy tmp1
        jmp print

; returns X = hero 0..3 or N set if cancelled
ask_hero
        lda #<s_which
        ldy #>s_which
        jsr inv_prompt
        lda #0
        jsr kbflush
        jsr joy_wait_release
        stz askh
        lda jpad
        beq _wait
        lda #<s_whichpad
        ldy #>s_whichpad
        jsr print
        lda #62                 ; '>'
        jsr _mark
_wait   jsr GETIN
        bne _key
        jsr joykey              ; controller: up/down and B, others cancel
        beq _wait
        cmp #$57
        beq _up
        cmp #$53
        beq _dn
        cmp #$20
        beq _ok
        cmp #KEY_ALL            ; (A too, it is what EQUIP was chosen with)
        beq _ok
        cmp #$41                ; not the other directions
        beq _wait
        cmp #$44
        beq _wait
        cmp #$45
        beq _wait
        cmp #$51
        beq _wait
_cancel ldx #$ff
        rts
_key    sec
        sbc #$31
        cmp #4
        bcs _cancel
        tax
        rts
_ok     ldx askh                ; (N clear)
        rts
_up     lda #$ff
        bra +
_dn     lda #1
+       pha
        lda #32
        jsr _mark
        pla
        clc
        adc askh
        and #3
        sta askh
        lda #62
        jsr _mark
        bra _wait
_mark   pha                     ; A = character before the hero's name
        lda askh
        asl a
        asl a
        clc
        adc askh
        adc #2
        sta prow
        lda #21
        sta pcol
        lda #7
        sta pcolor
        pla
        jmp putch
askh    .byte 0

inv_use
        ldx invsel
        ldy pack,x
        bne +
        rts
+       lda it_kind,y
        cmp #K_FOOD
        beq _food
        cmp #K_DRINK
        beq _drink
        cmp #K_HEAL
        beq _heal
        cmp #K_MANA
        beq _mana
        cmp #K_LIGHT
        beq _light
        cmp #K_REVIVE
        beq _revive
        cmp #K_WEAPON
        beq inv_equip
        cmp #K_RANGED
        beq inv_equip
        cmp #K_ARMOR
        beq inv_equip
        lda #<s_cantuse
        ldy #>s_cantuse
        jsr inv_prompt
        jmp waitkey
_food   lda it_val,y
        clc
        adc p_food
        bcc +
        lda #255
+       sta p_food
        jmp _consume
_drink  lda it_val,y
        clc
        adc p_water
        bcc +
        lda #255
+       sta p_water
        jmp _consume
_light  lda #255
        sta p_light
        jsr calc_light
        jmp _consume
_heal   sty tmp6
        jsr ask_hero
        bmi _r
        lda h_hp,x
        beq _r
        ldy tmp6
        lda it_val,y
        jsr heal_hero
        jmp _consume
_mana   sty tmp6
        jsr ask_hero
        bmi _r
        ldy tmp6
        lda it_val,y
        clc
        adc h_mp,x
        bcs +
        cmp h_maxmp,x
        bcc ++
+       lda h_maxmp,x
+       sta h_mp,x
        jmp _consume
_revive jsr ask_hero            ; a dead hero back at 1/4 of max HP
        bmi _r                  ; (the shrine gives 1/2)
        lda h_hp,x
        beq +
        lda #<s_notdead
        ldy #>s_notdead
        jsr inv_prompt
        jmp waitkey
+       lda h_maxhp,x
        lsr
        lsr
        bne +
        lda #1
+       sta h_hp,x
        stx tmp6
        jsr mb_clear
        ldx tmp6
        jsr mb_hero
        lda #<s_rises
        ldy #>s_rises
        jsr mb_str
        jsr msg_push
        lda #SFX_SPELL
        jsr sfx_play
_consume
        ldx invsel
        lda #0
        sta pack,x
        lda #SFX_PICK
        jsr sfx_play
        lda #1
        sta hudd
_r      rts

inv_equip
        ldx invsel
        ldy pack,x
        bne +
        rts
+       sty tmp6
        lda it_kind,y
        cmp #K_WEAPON
        beq +
        cmp #K_RANGED
        beq +
        cmp #K_ARMOR
        beq +
        rts
+       jsr ask_hero
        bmi _r
        ldy tmp6
        lda it_kind,y
        cmp #K_ARMOR
        beq _arm
        lda h_weapon,x
        sty tmp7
        ldy invsel
        sta pack,y
        lda tmp7
        sta h_weapon,x
        jmp _ok
_arm    lda h_armor,x
        sty tmp7
        ldy invsel
        sta pack,y
        lda tmp7
        sta h_armor,x
_ok     lda #SFX_CLICK
        jsr sfx_play
        lda #1
        sta hudd
_r      rts

inv_drop
        ldx invsel
        lda pack,x
        bne +
        rts
+       sta tmp6
        ldx #0
-       lda o_type,x
        beq +
        inx
        cpx #NOBJ
        bne -
        rts
+       lda tmp6
        sta o_type,x
        lda p_lvl
        sta o_lvl,x
        lda p_x
        sta o_x,x
        lda p_y
        sta o_y,x
        ldx invsel
        lda #0
        sta pack,x
        lda #SFX_DROP
        jmp sfx_play

inv_draw
        jsr full_on
        lda #<page_inv
        sta ptr0
        lda #>page_inv
        sta ptr0+1
        jsr draw_page
        lda jpad                ; a controller: its buttons instead of W/S
        beq +
        lda #22
        sta prow
        lda #1
        sta pcol
        lda #12
        sta pcolor
        lda #<s_invpad
        ldy #>s_invpad
        jsr print
+
        ; pack list rows 2..13
        lda #0
        sta tmp4
_pl     lda tmp4
        clc
        adc #2
        sta prow
        lda #0
        sta pcol
        lda #1
        sta pcolor
        lda tmp4
        cmp invsel
        bne +
        lda #7
        sta pcolor
        lda #62                 ; '>'
        bne ++
+       lda #32
+       jsr putch
        ldx tmp4
        ldy pack,x
        bne +
        lda #11
        sta pcolor
        lda #<s_empty
        ldy #>s_empty
        jsr print
        jmp _pn
+       sty tmp5
        lda it_nlo,y
        pha
        lda it_nhi,y
        tay
        pla
        jsr print
        lda #12
        sta pcol
        lda #12
        sta pcolor
        ldy tmp5
        ldx it_kind,y
        lda kind_nlo,x
        pha
        lda kind_nhi,x
        tay
        pla
        jsr print
        ldy tmp5
        ldx it_kind,y
        cpx #K_KEY
        bcs _pn
        lda #18
        sta pcol
        lda it_val,y
        jsr putnum3
_pn     inc tmp4
        lda tmp4
        cmp #PACKN
        bne _pl
        ; floor items rows 16..19
        lda #16
        sta tmp4
        ldx #0
_fl     stx tmp5
        lda o_type,x
        beq _fn
        lda o_lvl,x
        cmp p_lvl
        bne _fn
        lda o_x,x
        cmp p_x
        bne _fn
        lda o_y,x
        cmp p_y
        bne _fn
        lda tmp4
        sta prow
        lda #2
        sta pcol
        lda #13
        sta pcolor
        ldy o_type,x
        lda it_nlo,y
        pha
        lda it_nhi,y
        tay
        pla
        jsr print
        inc tmp4
        lda tmp4
        cmp #20
        beq _fd
_fn     ldx tmp5
        inx
        cpx #NOBJ
        bne _fl
_fd     ; food & water
        lda #21
        sta prow
        lda #7
        sta pcol
        lda #8
        sta pcolor
        lda p_food
        jsr putnum3
        lda #17
        sta pcol
        lda #14
        sta pcolor
        lda p_water
        jsr putnum3
        ; heroes on the right, 5 rows each from row 2
        lda #0
        sta curhero
_hr     lda curhero
        asl
        asl
        clc
        adc curhero
        adc #2
        sta tmp4
        sta prow
        lda #22
        sta pcol
        lda #1
        sta pcolor
        ldx curhero
        lda h_hp,x
        bne +
        lda #2
        sta pcolor
+       jsr mb_clear
        ldx curhero
        jsr mb_hero
        lda #<s_lv
        ldy #>s_lv
        jsr mb_str
        ldx curhero
        lda h_lvl,x
        jsr mb_num
        lda #0
        sta msgbuf+17
        lda #<msgbuf
        ldy #>msgbuf
        jsr print
        inc prow
        lda #22
        sta pcol
        lda #12
        sta pcolor
        lda curhero
        tax
        lda class_lo,x
        ldy class_hi,x
        jsr print
        lda #32
        jsr putch
        lda #<s_xp
        ldy #>s_xp
        jsr print
        ldx curhero
        lda h_xph,x
        beq +
        lda #255
        bne ++
+       lda h_xpl,x
+       jsr putnum3
        inc prow
        lda #22
        sta pcol
        lda #15
        sta pcolor
        lda #<s_str
        ldy #>s_str
        jsr print
        ldx curhero
        lda h_str,x
        jsr putnum3
        lda #<s_dex
        ldy #>s_dex
        jsr print
        ldx curhero
        lda h_dex,x
        jsr putnum3
        lda #<s_wis
        ldy #>s_wis
        jsr print
        ldx curhero
        lda h_wis,x
        jsr putnum3
        inc prow
        lda #22
        sta pcol
        lda #7
        sta pcolor
        lda #<s_wpn
        ldy #>s_wpn
        jsr print
        ldx curhero
        ldy h_weapon,x
        lda it_nlo,y
        pha
        lda it_nhi,y
        tay
        pla
        jsr print
        inc prow
        lda #22
        sta pcol
        lda #<s_arm
        ldy #>s_arm
        jsr print
        ldx curhero
        ldy h_armor,x
        lda it_nlo,y
        pha
        lda it_nhi,y
        tay
        pla
        jsr print
        inc curhero
        lda curhero
        cmp #4
        beq +
        jmp _hr
+       rts

; ---------------------------------------------------------------------------
; save and load: the state block, on the SD card (save.asm)
k_save  lda #<s_savq
        ldy #>s_savq
        jsr msg
        jsr waitkey
        cmp #$59
        beq +
        lda #<s_cancel
        ldy #>s_cancel
        jmp msg
+       lda #<s_working
        ldy #>s_working
        jsr msg
        jsr sfx_off
        jsr stash_level         ; the current level's changes go in the save
        jsr sv_save
        bcs _err
        lda #<s_saved
        ldy #>s_saved
        jsr msg
        jmp _done
_err    lda #2
        sta msgcolor
        lda #<s_saverr
        ldy #>s_saverr
        jsr msg
_done   lda frame
        sta lastframe
        rts

k_load  lda #<s_loadq
        ldy #>s_loadq
        jsr msg
        jsr waitkey
        cmp #$59
        beq +
        lda #<s_cancel
        ldy #>s_cancel
        jmp msg
+       jsr do_load
        bcs +
        lda #0                  ; the stairs screen while the level is set up
        jsr lc_begin
        jsr enter_level
        jsr clear_runes
        lda #1
        sta mmforce
        lda #0
        sta light
        jsr calc_light
        jsr lc_end
        lda #1
        sta redraw
        sta hudd
+       lda frame
        sta lastframe
        rts

; C=0 on success; C=1 and A/Y = the message otherwise
do_load jsr sfx_off
        jsr sv_load
        bcs _err
        lda #<s_loaded
        ldy #>s_loaded
        jsr msg
        clc
        rts
_err    pha
        lda #2
        sta msgcolor
        pla
        pha
        jsr msg
        pla
        sec
        rts

; ---------------------------------------------------------------------------
; sound (voice 1)
sid_init
        ldx #$18
        lda #0
-       sta SID+$00,x
        dex
        bpl -
        lda #$08
        sta SID+$03
        lda #$0f
        sta SID+$18
        rts

sfx_off sei
        lda #0
        sta sfx_timer
        sta SID+$04
        jsr smp_stop
        cli
        rts

; effect A, but if a recording is playing and A has one too, after that
sfx_next
        sei
        tax
        jsr smp_queue
        txa
        bcc sfx_play
        cli
        rts

sfx_play                        ; A = effect id
        tax
        sei
        lda #0
        sta SID+$04
        jsr smp_play            ; a recording, if there is one
        bcc +
        stz sfx_timer
        cli
        rts
+
        lda sfx_ad,x
        sta SID+$05
        lda #0                  ; sustain/release: none (the sound fades by its decay)
        sta SID+$06
        lda sfx_f,x
        sta sfx_freq
        sta SID+$01
        lda #0
        sta SID+$00
        lda sfx_sw,x
        sta sfx_sweep
        lda sfx_dur,x
        sta sfx_timer
        lda sfx_wv,x
        sta sfx_wave
        inc sid_trig            ; a new note, even if the gate never closed
        ora #1
        sta SID+$04
        cli
        rts

sfx_update                      ; called from the IRQ
        lda sfx_timer
        beq +
        dec sfx_timer
        beq _off
        lda sfx_freq
        clc
        adc sfx_sweep
        sta sfx_freq
        sta SID+$01
+       rts
_off    lda sfx_wave
        sta SID+$04
        rts

; ---------------------------------------------------------------------------
; level change screen. While the next level loads, the view is replaced by a
; text page: where the party is going, the level number, and a staircase
; whose light runs down it (or up it), animated from the raster interrupt.
; lc_begin: A = 0 down, 1 up, 2 fall.  lc_end: draws the new view while it
; is still hidden, then shows it.
LC_ROW  = 11                    ; first stair row
LC_COL  = 8                     ; first stair column (each step 6 wide, 3 along)
LC_MIN  = 30                    ; frames the screen stays up at least

lc_begin
        sta lc_dir
        lda frame
        sta lc_f0
        jsr full_on             ; text page, sprites off
        ldx lc_dir
        lda lc_tlo,x
        sta ptr1
        lda lc_thi,x
        sta ptr1+1
        ldy lc_tcol,x
        ldx #6
        lda #1
        jsr pat
        lda #<s_lclev
        sta ptr1
        lda #>s_lclev
        sta ptr1+1
        ldx #8
        ldy #16
        lda #15
        jsr pat
        ldx p_lvl               ; level number, 1 or 2 digits
        inx
        txa
        ldx #$30
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       pha
        cpx #$30
        beq +
        txa
        jsr putch
+       pla
        ora #$30
        jsr putch
        ldx #6                  ; the steps: solid bars (glyph 78)
-       lda lc_slo,x
        sta ptr0
        lda lc_shi,x
        sta ptr0+1
        ldy #5
        lda #78
-       sta (ptr0),y
        dey
        bpl -
        dex
        bpl --
        ldx lc_dir
        lda lc_spd,x
        sta lc_rate
        lda #1
        sta lc_t
        sta lc_on               ; the interrupt starts colouring them
        rts

lc_end  lda frame               ; a fast load still shows the screen briefly
        sec
        sbc lc_f0
        cmp #LC_MIN
        bcc lc_end
        lda #0
        sta lc_on
        lda #>SCREEN            ; render prints to the game screen
        sta scrhi
        jsr render              ; new view into the hidden bitmap
        jmp resume_screen

; from the raster interrupt while lc_on is set
lc_anim dec lc_t
        bne _out
        lda lc_rate
        sta lc_t
        lda lc_dir
        cmp #1
        beq _up
        inc lc_ph               ; light runs down the stairs
        jmp +
_up     dec lc_ph               ; ... or up them
+       ldx #6
-       lda lc_clo,x
        sta _st+1
        lda lc_chi,x
        sta _st+2
        txa
        sec
        sbc lc_ph
        and #7
        tay
        lda lc_grad,y
        ldy #5
_st     sta COLRAM,y
        dey
        bpl _st
        dex
        bpl -
_out    rts

lc_on   .byte 0
lc_dir  .byte 0
lc_ph   .byte 0
lc_t    .byte 0
lc_rate .byte 0
lc_f0   .byte 0
lc_offs = (LC_ROW + range(7)) * 40 + LC_COL + range(7) * 3
lc_slo  .byte <(SCREEN2 + lc_offs)
lc_shi  .byte >(SCREEN2 + lc_offs)
lc_clo  .byte <(COLRAM + lc_offs)
lc_chi  .byte >(COLRAM + lc_offs)
lc_grad .byte 1, 15, 12, 11, 11, 11, 11, 12
lc_spd  .byte 5, 5, 2           ; frames per step: down, up, fall
lc_tlo  .byte <s_lcdown, <s_lcup, <s_lcfall
lc_thi  .byte >s_lcdown, >s_lcup, >s_lcfall
lc_tcol .byte 15, 16, 16        ; centred
