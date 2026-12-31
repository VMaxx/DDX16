; ===========================================================================
;  GAME - rules, party, monsters, combat, magic, time
; ===========================================================================

new_game                        ; (rd_on is set)
        lda #0                  ; empty object and monster tables; levels are
        ldx #NOBJ-1             ; filled in as the party first reaches them
-       sta o_type,x
        dex
        cpx #$ff                ; (tables of up to 255: no bpl)
        bne -
        ldx #NMON-1
-       sta m_type,x
        dex
        cpx #$ff
        bne -
        ldx #NLEV-1
-       sta lv_seen,x
        dex
        bpl -
        ldx #3
-       lda hi_hp,x
        sta h_hp,x
        sta h_maxhp,x
        lda hi_st,x
        sta h_st,x
        sta h_maxst,x
        lda hi_mp,x
        sta h_mp,x
        sta h_maxmp,x
        lda hi_str,x
        sta h_str,x
        lda hi_dex,x
        sta h_dex,x
        lda hi_wis,x
        sta h_wis,x
        lda hi_weapon,x
        sta h_weapon,x
        lda #1
        sta h_lvl,x
        lda #0
        sta h_armor,x
        sta h_xpl,x
        sta h_xph,x
        sta h_cool,x
        sta h_flash,x
        sta h_pois,x
        dex
        bpl -
        ldx #NHID
-       stz ht_done,x
        dex
        bpl -
        ldx #PACKN-1
-       lda pack_init,x
        sta pack,x
        dex
        bpl -
        lda #START_LVL
        sta p_lvl
        lda #START_X
        sta p_x
        lda #START_Y
        sta p_y
        lda #START_DIR
        sta p_dir
        .if TRYLEVEL > 1
        lda rd_on
        bne +
        jsr try_party
+
        .endif
        lda #128  ;set water and food to 128
        sta p_food
        sta p_water
        lda #255
        sta p_light
        lda #0
        sta p_ward
        lda #3
        sta p_caster
        rts

        .if TRYLEVEL > 1
; a party about as strong as one that got here the long way: heroes of the
; level's number, with what that brings on average (give_xp), and the weapons
; and armour there are to find on the levels before it (tools\build_data.py)
TRYUP = TRYLEVEL - 1
try_party
        ldx #3
-       lda #TRYLEVEL
        sta h_lvl,x
        lda #<(40 * TRYUP)
        sta h_xpl,x
        lda #>(40 * TRYUP)
        sta h_xph,x
        lda h_maxhp,x
        clc
        adc #TRYUP * 15 / 2
        sta h_maxhp,x
        sta h_hp,x
        lda h_maxst,x
        clc
        adc #TRYUP * 4
        sta h_maxst,x
        sta h_st,x
        lda h_maxmp,x
        beq +
        clc
        adc #TRYUP * 5
        sta h_maxmp,x
        sta h_mp,x
+       lda h_str,x
        clc
        adc #TRYUP
        sta h_str,x
        lda h_dex,x
        clc
        adc #TRYUP
        sta h_dex,x
        lda h_wis,x
        clc
        adc #TRYUP
        sta h_wis,x
        lda _armor,x
        sta h_armor,x
        dex
        bpl -
        .if TRYLEVEL > 4
        lda #6                  ; the bow
        sta h_weapon+2
        .endif
        lda #TRYW0
        sta h_weapon
        lda #TRYW1
        sta h_weapon+1
        ldx #PACKN-1
-       lda _pack,x
        sta pack,x
        dex
        bpl -
        rts
        .if TRYLEVEL > 10       ; 1 dagger, 2 sword, 3 axe, 4 mace
TRYW0   = 3
TRYW1   = 3
        .elsif TRYLEVEL > 6
TRYW0   = 3
TRYW1   = 2
        .elsif TRYLEVEL > 3
TRYW0   = 2
TRYW1   = 4
        .else
TRYW0   = 4
TRYW1   = 1
        .endif
        .if TRYLEVEL > 8        ; 16 leathers, 17 chainmail
_armor  .byte 17, 16, 16, 0
        .elsif TRYLEVEL > 5
_armor  .byte 16, 16, 0, 0
        .else
_armor  .byte 16, 0, 0, 0
        .endif
_pack   .byte 7, 7, 9, 9, 10, 10, 14, 14, 14, 15, 15, 0 ; torches, bread, water, potions
        .endif

start_game                      ; game_screen must already be set up
        lda #0                  ; the stairs screen hides the first drawing
        jsr lc_begin
        jsr enter_level
        lda #0
        sta resting
        sta flash_t
        sta secc
        jsr clear_runes
        lda #6
        sta foodc
        lda #4
        sta waterc
        lda #0
        sta light
        jsr calc_light
        jsr lc_end
        lda #1
        sta redraw
        sta hudd
        jsr show_floor_items
        lda frame
        sta lastframe
        jmp game_loop

; ---------------------------------------------------------------------------
; random numbers (16-bit Galois LFSR). rnd: A = random, X/Y kept
rnd     lsr rngB
        ror rngA
        bcc +
        lda rngB
        eor #$b4
        sta rngB
+       lda rngA
        eor rngB
        rts

; rndn: A = n -> A = 0..n-1 (X/Y kept)
rndn    sta mul_b
        jsr rnd
        jsr rnd
mulhi   sta mul_a               ; A = (mul_a * mul_b) >> 8
        stx rsx
        lda #0
        ldx #8
        lsr mul_a
-       bcc +
        clc
        adc mul_b
+       ror
        ror mul_a
        dex
        bne -
        ldx rsx
        rts

absa    bpl +
        eor #$ff
        clc
        adc #1
+       rts

; light: how many squares ahead are lit, 1-3. dark: the view's colours, from 0
; (over 3/4 of the torch left) in steps of 1/8 to 7 (burnt out)
calc_light
        lda p_light
        beq _out
        dec a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        eor #$ff                ; 6 - it, at least 0
        sec
        adc #6
        bpl +
        lda #0
        bra +
_out    lda #7
+       cmp dark
        beq +
        sta dark
        lda #1
        sta redraw
+       lda #1
        ldx p_light
        beq +
        lda #2
        cpx #128
        bcc +
        lda #3
+       cmp light
        beq +
        sta light
        lda #1
        sta redraw
+       rts

flash   sta VIC+$20               ; A = border colour
        lda #6
        sta flash_t
        rts

; ---------------------------------------------------------------------------
; party movement. A = relative direction (0 fwd, 1 right, 2 back, 3 left)
do_move
        clc
        adc p_dir
        and #3
        tax
        lda p_x
        clc
        adc dir_dx,x
        sta tx
        lda p_y
        clc
        adc dir_dy,x
        sta ty
        ldx tx
        ldy ty
        jsr cellat
        and #$0f
        cmp #T_STDN
        beq _down
        cmp #T_STUP
        beq _up
        tax
        lda passP,x
        beq _blocked
        jsr mon_at
        bcs _blocked
        lda tx
        sta p_x
        lda ty
        sta p_y
        lda #STEP_TIME
        sta stept
        lda #SFX_STEP
        jsr sfx_play
        lda #1
        sta redraw
        jmp enter_cell
_blocked
        lda #SFX_BUMP
        jmp sfx_play
_down   lda p_lvl
        cmp #NLEV-1
        bcs _blocked
        jsr stash_level
        inc p_lvl
        lda #0
        sta lc_dir
        lda #<s_descend
        ldy #>s_descend
        jmp _stairs
_up     lda p_lvl
        beq _blocked
        jsr stash_level
        dec p_lvl
        lda #1
        sta lc_dir
        lda #<s_ascend
        ldy #>s_ascend
_stairs jsr msg
        lda lc_dir
        jsr lc_begin
        jsr enter_level
        ldx #0                  ; (before lc_end: drawing the view changes tx and ty)
_try    stx tmp5
        lda tx
        clc
        adc dir_dx,x
        sta vx
        lda ty
        clc
        adc dir_dy,x
        sta vy
        ldx vx
        ldy vy
        jsr cellat
        and #$0f
        tax
        lda passP,x
        beq _nt
        lda vx
        sta p_x
        lda vy
        sta p_y
        lda tmp5
        sta p_dir
        jmp _arr
_nt     ldx tmp5
        inx
        cpx #4
        bne _try
_arr    jsr lc_end
        lda #SFX_STEP
        jsr sfx_play
        lda #1
        sta redraw
        sta hudd
        jmp show_floor_items

; effects of the square the party just entered
enter_cell
        ldx p_x
        ldy p_y
        jsr cellat
        and #$0f
        cmp #T_PIT
        beq _pit
        cmp #T_PLATE
        beq _trig
        cmp #T_TELE
        beq _go
        .if NHID
        lda rd_on               ; a hidden trap? Each goes off once
        bne _nohid
        ldx #NHID-1
-       lda ht_done,x
        bne +
        lda ht_lvl,x
        cmp p_lvl
        bne +
        lda ht_x,x
        cmp p_x
        bne +
        lda ht_y,x
        cmp p_y
        bne +
        inc ht_done,x
        bra _trig
+       dex
        bpl -
_nohid
        .endif
        jmp show_floor_items
_trig   lda #SFX_CLICK
        jsr sfx_play
_go     lda p_x
        sta tx
        lda p_y
        sta ty
        jsr run_trigger
        jmp show_floor_items
_pit    lda p_lvl
        cmp #NLEV-1
        bcc +
        jmp show_floor_items
+       jsr stash_level
        inc p_lvl
        lda #<s_fall
        ldy #>s_fall
        jsr msg
        lda #2
        jsr lc_begin
        jsr enter_level
        jsr lc_end
        lda #SFX_DIE
        jsr sfx_play
        lda #2
        jsr flash
        ldx #3
-       lda h_hp,x
        beq +
        lda #8
        jsr rndn
        clc
        adc #3
        sta dmg
        jsr hero_damage
+       dex
        bpl -
        lda #1
        sta redraw
        sta hudd
        jmp enter_cell

; ---------------------------------------------------------------------------
; SPACE: use what is in front of the party
interact
        ldx p_dir
        lda p_x
        clc
        adc dir_dx,x
        sta tx
        lda p_y
        clc
        adc dir_dy,x
        sta ty
        ldx tx
        ldy ty
        jsr cellat
        sta tcell
        and #$0f
        cmp #T_DOORC
        beq _doorc
        cmp #T_DOORO
        beq _dooro
        cmp #T_LOCKED
        beq _locked
        cmp #T_GATEC
        beq _gate
        cmp #T_SWITCH
        beq _switch
        cmp #T_FOUNT
        bne +
        jmp _fount
+       cmp #T_SHRINE
        bne +
        jmp _shrine
+       cmp #T_WRIT
        beq _writ
        cmp #T_STDN
        bne +
        lda #<s_stairsdn
        ldy #>s_stairsdn
        jmp msg
+       cmp #T_STUP
        bne +
        lda #<s_stairsup
        ldy #>s_stairsup
        jmp msg
+       rts
_doorc  lda tcell
        and #$f0
        ora #T_DOORO
_setd   jsr setcell
        lda #SFX_DOOR
        jsr sfx_play
        lda #1
        sta redraw
        rts
_dooro  lda tcell
        and #F_GATE
        bne _gate
        jsr mon_at
        bcs +
        lda tcell
        and #$f0
        ora #T_DOORC
        jmp _setd
+       rts
_gate   lda #<s_gate
        ldy #>s_gate
        jmp msg
_switch lda #SFX_SWITCH
        jsr sfx_play
        jmp run_trigger
_writ   jmp run_trigger
_locked lda tcell
        lsr
        lsr
        lsr
        lsr
        and #3
        sta tmp6
        ldx #0
-       ldy pack,x
        lda it_kind,y
        cmp #K_KEY
        bne +
        lda it_val,y
        cmp tmp6
        beq _haskey
+       inx
        cpx #PACKN
        bne -
        lda #SFX_LOCKED
        jsr sfx_play
        lda #<s_locked
        ldy #>s_locked
        jmp msg
_haskey lda #0
        sta pack,x
        lda tcell
        and #F_EXPL
        ora #T_DOORO
        jsr setcell
        lda #<s_unlock
        ldy #>s_unlock
        jsr msg
        lda #SFX_UNLOCK
        jsr sfx_play
        lda #SFX_DOOR
        jsr sfx_next
        lda #1
        sta redraw
        rts
_fount  lda #255
        sta p_water
        lda #1
        sta hudd
        lda #SFX_FOUNT
        jsr sfx_play
        lda #<s_fount
        ldy #>s_fount
        jmp msg
_shrine ldx #3
-       lda h_maxhp,x
        ldy h_hp,x
        bne +
        lsr
+       sta h_hp,x
        stz h_pois,x
        dex
        bpl -
        lda #1
        sta hudd
        lda #SFX_SHRINE
        jsr sfx_play
        lda #7
        jsr flash
        lda #<s_shrine
        ldy #>s_shrine
        jmp msg

; run every trigger at (tx,ty) on the current level, in order
; a switch's lever is up while the (first) gate it works is raised. The map has
; the levers right after a level is set up and after each switch or plate.
set_levers
        ldx #NTRIG-1
_lv     lda tr_act,x
        cmp #4                  ; 1-3 work a gate
        bcs _nl
        lda tr_lvl,x
        cmp p_lvl
        bne _nl
        phx
        ldy tr_a2,x
        lda tr_a1,x
        tax
        jsr cellat
        plx
        and #$0f
        eor #T_DOORO            ; 0: raised
        cmp #1
        lda #0
        bcs +
        lda #F_UP
+       sta tr_k
        phx
        ldy tr_y,x
        lda tr_x,x
        tax
        jsr cellat
        plx
        tay
        and #$0f
        cmp #T_SWITCH
        bne _nl
        tya
        and #255-F_UP
        ora tr_k
        sta (cp)
_nl     dex
        bpl _lv
        rts

run_trigger
        ldx #0
_lp     lda tr_lvl,x
        cmp p_lvl
        bne _nx
        lda tr_x,x
        cmp tx
        bne _nx
        lda tr_y,x
        cmp ty
        bne _nx
        stx tr_i
        jsr _do
        ldx tr_i
_nx     inx
        cpx #NTRIG
        bne _lp
        jmp set_levers
_do     lda tr_act,x
        cmp #4
        beq _tele
        cmp #5
        beq _msg
        bcc +
        jmp trap
+       sta tr_k                ; 1 toggle, 2 open, 3 close the gate at a1,a2
        lda tx
        pha
        lda ty
        pha
        lda tr_a1,x
        sta tx
        lda tr_a2,x
        sta ty
        jsr _gate
        pla
        sta ty
        pla
        sta tx
        rts
_gate   ldx tx
        ldy ty
        jsr cellat
        sta tcell
        and #$0f
        cmp #T_GATEC
        bne _isup
        lda tr_k                ; closed: toggle or open raise it
        cmp #3
        beq _r
        lda tcell
        and #$f0
        ora #T_DOORO
        jsr setcell
        lda #<s_gateup
        ldy #>s_gateup
        jmp _tg
_isup   cmp #T_DOORO
        bne _r
        lda tr_k                ; open: toggle or close drop it,
        cmp #2
        beq _r
        jsr mon_at              ; unless a monster
        bcs _r
        lda tx                  ; or the party is under it
        cmp p_x
        bne +
        lda ty
        cmp p_y
        beq _r
+       lda tcell
        and #$f0
        ora #T_GATEC
        jsr setcell
        lda #<s_gatedn
        ldy #>s_gatedn
_tg     jsr msg
        lda #SFX_GATE           ; (after the switch's sound)
        jsr sfx_next
        lda #1
        sta redraw
_r      rts
_tele   lda tr_a1,x
        sta p_x
        lda tr_a2,x
        sta p_y
        lda #SFX_TELE
        jsr sfx_play
        lda #3
        jsr flash
        lda #1
        sta redraw
        lda #<s_tele
        ldy #>s_tele
        jmp msg
_msg    lda tr_a1,x
        asl
        tax
        stx tmp5
        lda #7
        sta msgcolor
        lda wmsg_lo,x
        ldy wmsg_hi,x
        jsr msg
        ldx tmp5
        lda #7
        sta msgcolor
        lda wmsg_lo+1,x
        ldy wmsg_hi+1,x
        jmp msg

; ---------------------------------------------------------------------------
; objects
obj_here
        ldx #0
obj_from                        ; from object X on
-       lda o_type,x
        beq +
        lda o_lvl,x
        cmp p_lvl
        bne +
        lda o_x,x
        cmp p_x
        bne +
        lda o_y,x
        cmp p_y
        bne +
        sec
        rts
+       inx
        cpx #NOBJ
        bne -
        clc
        rts

; "HERE: AXE", "HERE: AXE AND APPLE", "HERE: AXE, APPLE AND 2 MORE"
show_floor_items
        jsr obj_here
        bcs +
        rts
+       stx tmp5                ; first item
        lda #$ff
        sta tmp6                ; second
        lda #0
        sta tmp7                ; how many more
_scan   inx
        cpx #NOBJ
        beq _list
        jsr obj_from
        bcc _list
        lda tmp6
        bpl +
        stx tmp6
        jmp _scan
+       inc tmp7
        jmp _scan
_list   jsr mb_clear
        lda #<s_yousee
        ldy #>s_yousee
        jsr mb_str
        ldx tmp5
        lda o_type,x
        jsr mb_itemname
        lda tmp6
        bmi _end
        lda tmp7
        bne +
        lda #<s_and
        ldy #>s_and
        bne ++
+       lda #<s_comma
        ldy #>s_comma
+       jsr mb_str
        ldx tmp6
        lda o_type,x
        jsr mb_itemname
        lda tmp7
        beq _end
        lda #<s_and
        ldy #>s_and
        jsr mb_str
        lda tmp7
        jsr mb_num
        lda #<s_more
        ldy #>s_more
        jsr mb_str
_end    lda #13
        sta msgcolor
        jmp msg_push

pack_free
        ldx #0
-       lda pack,x
        beq +
        inx
        cpx #PACKN
        bne -
        clc
        rts
+       sec
        rts

; G: open a closed chest here, else take the first item that is not a chest
do_get
        jsr obj_here
        bcs _scan
        lda #<s_nothing
        ldy #>s_nothing
        jmp msg
_scan   lda o_type,x
        cmp #IT_CHEST
        bne +
        jmp open_chest
+       inx
        cpx #NOBJ
        beq +
        jsr obj_from
        bcs _scan
+       jsr obj_here
_tk     bcc _empty
        ldy o_type,x
        lda it_kind,y
        cmp #K_CHEST
        bcc _got
        inx
        cpx #NOBJ
        beq _empty
        jsr obj_from
        jmp _tk
_empty  lda #<s_chempty         ; only an open chest here
        ldy #>s_chempty
        jmp msg
_got    stx tmp5
        lda o_type,x
        cmp #IT_HEART
        bne +
        jmp win_game
+       jsr pack_free
        bcs +
        lda #<s_packfull
        ldy #>s_packfull
        jmp msg
+       ldy tmp5
        lda o_type,y
        sta pack,x
        sta tmp6
        lda #0
        sta o_type,y
        jsr mb_clear
        lda #<s_taken
        ldy #>s_taken
        jsr mb_str
        lda tmp6
        jsr mb_itemname
        jsr msg_push
        lda #SFX_PICK
        jsr sfx_play
        lda #1
        sta hudd
        sta redraw
        jmp show_floor_items

; X = a closed chest on the party's square. A hidden lock marker on the
; square (level p_lvl+$c0, type = the key) needs that key in the pack; the
; key is used up, as with doors. Then the contents (level p_lvl+$80) come out.
open_chest
        stx tmp5
        lda p_lvl
        ora #$c0
        jsr hidden_here
        bcc _nolock
        stx tmp7                ; the lock
        lda o_type,x
        ldx #0
-       cmp pack,x
        beq _key
        inx
        cpx #PACKN
        bne -
        sta tmp6
        lda #SFX_CHLOCK
        jsr sfx_play
        jsr mb_clear
        lda #<s_chlock
        ldy #>s_chlock
        jsr mb_str
        lda tmp6
        jsr mb_itemname
        jmp msg_push
_key    lda #0
        sta pack,x
        ldx tmp7
        sta o_type,x
        lda #1
        sta hudd
        lda #SFX_UNLOCK
        jsr sfx_play
        lda #<s_chkey
        ldy #>s_chkey
        bne _open
_nolock lda #<s_chopen
        ldy #>s_chopen
_open   jsr msg
        ldx tmp5
        lda #IT_OPENCH
        sta o_type,x
        lda p_lvl
        ora #$80
-       jsr hidden_here         ; each hidden item here joins the level
        bcc +
        lda p_lvl
        sta o_lvl,x
        ora #$80
        bne -
+       lda #SFX_CHEST          ; (after the lock's)
        jsr sfx_next
        lda #1
        sta redraw
        jmp show_floor_items

; A = o_lvl to look for on the party's square: C=1, X = the object
hidden_here
        sta tmp6
        ldx #0
-       lda o_type,x
        beq +
        lda o_lvl,x
        cmp tmp6
        bne +
        lda o_x,x
        cmp p_x
        bne +
        lda o_y,x
        cmp p_y
        bne +
        sec
        rts
+       inx
        cpx #NOBJ
        bne -
        clc
        rts

; ---------------------------------------------------------------------------
; time
tick
        ldx #3
-       lda h_cool,x
        beq +
        dec h_cool,x
        bne +
        lda #1
        sta hudd
+       lda h_flash,x
        beq +
        dec h_flash,x
        bne +
        lda #1
        sta hudd
+       dex
        bpl -
        lda flash_t
        beq +
        dec flash_t
        bne +
        lda #0
        sta VIC+$20
+       lda atk_t               ; an attack picture is showing: back to normal
        beq +
        dec atk_t
        jsr boss_step           ; (boss.asm) C=1: its next picture
        bcs _atk
        bne +
_atk    lda #1
        sta redraw
+       jsr mon_update
        jsr mark_attackers      ; (render.asm)
        lda resting
        beq +
        lda secc
        clc
        adc #6
        sta secc
+       inc secc
        lda secc
        cmp #50
        bcc +
        sbc #50
        sta secc
        jmp second
+       rts

second
        inc secs
        lda #1
        sta hudd
        dec foodc
        bne +
        lda #6
        sta foodc
        lda p_food
        beq +
        dec p_food
+       dec waterc
        bne +
        lda #4
        sta waterc
        lda p_water
        beq +
        dec p_water
+       lda secs
        and #1
        bne +
        lda p_light
        beq +
        dec p_light
+       jsr calc_light
        lda p_ward
        beq +
        dec p_ward
+       lda p_food
        beq _hungry
        lda p_water
        beq _hungry
        lda #0
        sta pflag
        jmp _regen
_hungry lda #1
        sta pflag
        lda secs
        and #15
        bne _regen
        lda p_food
        bne +
        lda #<s_starving
        ldy #>s_starving
        jsr msg
        jmp _regen
+       lda #<s_thirsty
        ldy #>s_thirsty
        jsr msg
_regen  ldx #3
_h      lda h_hp,x
        bne +
        jmp _nh
+       lda h_st,x
        cmp h_maxst,x
        bcs +
        inc h_st,x
+       lda secs
        and #1
        bne +
        lda h_mp,x
        cmp h_maxmp,x
        bcs +
        inc h_mp,x
+       lda h_pois,x            ; poison: 1 HP every 2 seconds, never the last one,
        beq _well               ; and no healing by itself
        lda secs
        and #1
        bne _nh
        dec h_pois,x
        lda h_hp,x
        cmp #2
        bcc _nh
        dec h_hp,x
        bra _nh
_well   lda secs
        and #3
        bne _nh
        lda pflag
        bne _starve
        lda h_hp,x
        cmp h_maxhp,x
        bcs _nh
        inc h_hp,x
        jmp _nh
_starve lda #1
        sta dmg
        jsr hero_damage
_nh     dex
        bmi +
        jmp _h
+       rts

check_dead
        lda h_hp
        ora h_hp+1
        ora h_hp+2
        ora h_hp+3
        bne +
        jmp game_over
+       rts

; X = hero, dmg = amount. Keeps X.
hero_damage
        stx hdx
        lda h_hp,x
        sec
        sbc dmg
        bcs +
        lda #0
+       sta h_hp,x
        lda #25
        sta h_flash,x
        lda #1
        sta hudd
        lda h_hp,x
        bne +
        lda #0
        sta h_cool,x
        sta h_pois,x
        jsr mb_clear
        ldx hdx
        jsr mb_hero
        lda #<s_dies
        ldy #>s_dies
        jsr mb_str
        lda #2
        sta msgcolor
        jsr msg_push
+       ldx hdx
        rts

; X = hero, A = amount; it cures poison too
heal_hero
        stz h_pois,x
        clc
        adc h_hp,x
        bcs +
        cmp h_maxhp,x
        bcc ++
+       lda h_maxhp,x
+       sta h_hp,x
        rts

; ---------------------------------------------------------------------------
; monsters
; the monsters on the current level are listed in lvmon (built by
; list_monsters on arrival), so these loops skip the other levels' monsters
mon_at  ldy #0                  ; C=1, X = monster at tx,ty
-       cpy lvmon_n
        beq _none
        ldx lvmon,y
        lda m_type,x
        beq +
        lda m_x,x
        cmp tx
        bne +
        lda m_y,x
        cmp ty
        bne +
        sec
        rts
+       iny
        bne -
_none   clc
        rts

mon_update
        ldy #0
_loop   cpy lvmon_n
        beq _end
        sty mu_i
        ldx lvmon,y
        stx curmon
        lda m_type,x
        beq _next
        lda m_flash,x
        beq +
        dec m_flash,x
        bne +
        lda #1
        sta redraw
+       dec m_timer,x
        bne _next
        jsr mon_act
_next   ldy mu_i
        iny
        bne _loop
_end    rts

; list the current level's monster slots in lvmon
list_monsters
        jsr ma_clear            ; (render.asm)
        stz ma_mask
        ldy #0
        ldx #NMON-1
-       lda m_type,x
        beq +
        lda m_lvl,x
        cmp p_lvl
        bne +
        txa
        sta lvmon,y
        iny
        cpy #LVMON
        beq ++
+       dex
        cpx #$ff
        bne -
+       sty lvmon_n
        rts

mon_act
        ldy m_type,x
        lda mt_speed,y
        sta tmp6
        lda #16
        jsr rndn
        clc
        adc tmp6
        ldx curmon
        sta m_timer,x
        lda p_x
        sec
        sbc m_x,x
        sta mdx
        jsr absa
        sta adx
        lda p_y
        sec
        sbc m_y,x
        sta mdy
        jsr absa
        sta ady
        clc
        adc adx
        cmp #1
        bne +
        jmp mon_attack
+       lda adx
        cmp #8
        bcs _wander
        lda ady
        cmp #8
        bcs _wander
        lda adx
        cmp ady
        bcc _yfirst
        jsr _tryx
        bcs _done
        jsr _tryy
        bcs _done
        jmp _wander
_yfirst jsr _tryy
        bcs _done
        jsr _tryx
        bcs _done
_wander jsr rnd
        bmi _done
        lda #4
        jsr rndn
        tax
        lda dir_dx,x
        sta tmp0
        lda dir_dy,x
        sta tmp1
        jmp mon_step
_done   rts
_tryx   lda mdx
        beq _fail
        bmi +
        lda #1
        bne ++
+       lda #$ff
+       sta tmp0
        lda #0
        sta tmp1
        jmp mon_step
_tryy   lda mdy
        beq _fail
        bmi +
        lda #1
        bne ++
+       lda #$ff
+       sta tmp1
        lda #0
        sta tmp0
        jmp mon_step
_fail   clc
        rts

; move curmon by (tmp0,tmp1) if possible. C=1 moved
mon_step
        ldx curmon
        lda m_x,x
        clc
        adc tmp0
        sta tx
        lda m_y,x
        clc
        adc tmp1
        sta ty
        lda tx
        cmp p_x
        bne +
        lda ty
        cmp p_y
        beq _no
+       ldx tx
        ldy ty
        jsr cellat
        and #$0f
        tax
        lda passM,x
        beq _no
        jsr mon_at
        bcs _no
        ldx curmon
        lda tx
        sta m_x,x
        lda ty
        sta m_y,x
        lda adx
        clc
        adc ady
        cmp #7
        bcs +
        lda #1
        sta redraw
+       sec
        rts
_no     clc
        rts

pick_target
        jsr rnd
        and #1
        tax
        lda h_hp,x
        bne _ok
        txa
        eor #1
        tax
        lda h_hp,x
        bne _ok
        jsr rnd
        and #1
        ora #2
        tax
        lda h_hp,x
        bne _ok
        txa
        eor #1
        tax
        lda h_hp,x
        bne _ok
        ldx #$ff
_ok     rts

; ---------------------------------------------------------------------------
; traps: A = the trigger's action (6 arrow, 7 poison), X = trigger, tr_a1 = how much
trap    cmp #7
        beq _gas
        lda tr_a1,x
        sta tmp6
        lda #SFX_ARROW
        jsr sfx_play
        jsr pick_target
        cpx #$ff
        beq _r
        stx curhero
        lda h_dex,x             ; it misses with a chance of twice DEX in 100
        asl a
        sta tmp7
        lda #100
        jsr rndn
        cmp tmp7
        bcs +
        lda #<s_dodge
        ldy #>s_dodge
        jmp hero_msg
+       lda tmp6                ; half of it to one and a half times
        jsr rndn
        sta tmp7
        lda tmp6
        lsr a
        sec
        adc tmp7
        ldx curhero
        ldy h_armor,x
        sec
        sbc it_val,y
        beq _one
        bcs +
_one    lda #1
+       sta dmg
        jsr mb_clear
        lda #<s_arrow
        ldy #>s_arrow
        jsr mb_str
        ldx curhero
        jsr mb_hero
        lda #<s_for
        ldy #>s_for
        jsr mb_str
        lda dmg
        jsr mb_num
        lda #2
        sta msgcolor
        jsr msg_push
        ldx curhero
        jsr hero_damage
        lda #2
        bra _fl
_gas    lda tr_a1,x
        ldx #3
-       ldy h_hp,x
        beq +
        cmp h_pois,x            ; (not less than there is already)
        bcc +
        sta h_pois,x
+       dex
        bpl -
        lda #SFX_GAS
        jsr sfx_play
        lda #5
        sta msgcolor
        lda #<s_gas
        ldy #>s_gas
        jsr msg
        lda #5
_fl     jsr flash
        lda #1
        sta hudd
        stz resting
_r      rts

; A = the effect to play, unless monster curmon has its own attack sound
mon_sound
        ldx curmon
        ldy m_type,x
        ldx mt_sfx,y
        beq +
        txa
+       jmp sfx_play

; monster type tmp6 dies: its death recording, or its attack's slower and
; fading, or the simple sound. Keeps tmp6.
mon_death
        sei
        lda tmp6
        clc
        adc #SFX_DEATH - 1
        tax
        jsr smp_play
        bcs _ok
        ldy tmp6
        ldx mt_sfx,y
        beq _plain
        jsr smp_play
        bcc _plain
        jsr smp_dying
_ok     cli
        rts
_plain  lda #SFX_DIE
        jmp sfx_play            ; (does the cli)

mon_attack
        jsr pick_target
        cpx #$ff
        bne +
        rts
+       stx curhero
        jsr mark_attack         ; a red dot on the map (render.asm)
        lda curmon              ; the one in front shows its attack picture
        cmp monvis
        bne +
        sta atk_m
        jsr boss_time           ; A = 16 frames, a boss takes longer
        sta atk_t
        lda #1
        sta redraw
+
        lda #100
        jsr rndn
        cmp #72
        bcc +
        lda #SFX_SWING          ; a miss (or the monster's own sound)
        bne mon_sound
+       ldx curmon
        ldy m_type,x
        lda mt_atk,y
        sta tmp6
        jsr rndn
        sta tmp7
        lda tmp6
        lsr
        sec
        adc tmp7
        sta dmg
        ldx curhero
        ldy h_armor,x
        lda it_val,y
        sta tmp7
        lda dmg
        sec
        sbc tmp7
        bcc _one
        bne +
_one    lda #1
+       sta dmg
        lda p_ward
        beq +
        lsr dmg
        bne +
        inc dmg
+       jsr mb_clear
        ldx curmon
        lda m_type,x
        jsr mb_monname
        lda #<s_hits
        ldy #>s_hits
        jsr mb_str
        ldx curhero
        jsr mb_hero
        lda #<s_for
        ldy #>s_for
        jsr mb_str
        lda dmg
        jsr mb_num
        ldx curmon              ; which side is it on? (not drawn unless ahead)
        lda m_x,x
        sec
        sbc p_x
        sta tmp6
        lda m_y,x
        sec
        sbc p_y
        sta tmp7
        ldy #3
-       lda dir_dx,y
        cmp tmp6
        bne +
        lda dir_dy,y
        cmp tmp7
        beq ++
+       dey
        bpl -
        bmi _side
+       tya
        sec
        sbc p_dir
        and #3                  ; 0 ahead, 1 right, 2 behind, 3 left
        beq _side
        tax
        lda s_side_lo-1,x
        ldy #>s_right
        jsr mb_str
_side   lda #10
        sta msgcolor
        jsr msg_push
        ldx curhero
        jsr hero_damage
        lda #SFX_HURT           ; a hit (or the monster's own sound)
        jsr mon_sound
        lda #2
        jsr flash
        lda #0
        sta resting
        rts

; ---------------------------------------------------------------------------
; combat: X = hero
hero_attack
        stx curhero
        lda h_hp,x
        bne +
        lda #<s_isdead
        ldy #>s_isdead
        jmp hero_msg
+       lda h_cool,x
        beq +
        rts
+       lda h_st,x
        cmp #4
        bcs +
        lda #<s_tired
        ldy #>s_tired
        jmp hero_msg
+       sbc #3
        sta h_st,x
        lda #1
        sta hudd
        ldy h_weapon,x
        lda it_kind,y
        cmp #K_RANGED
        beq _ranged
        cpx #2
        bcc _front
        lda h_hp-2,x
        beq _front
        lda #<s_cantreach
        ldy #>s_cantreach
        jmp hero_msg
_front  lda #45
        sta h_cool,x
        lda #SFX_SWING
        jsr sfx_play
        ldx p_dir
        lda p_x
        clc
        adc dir_dx,x
        sta tx
        lda p_y
        clc
        adc dir_dy,x
        sta ty
        jsr mon_at
        bcs +
        lda #<s_swings
        ldy #>s_swings
        jmp hero_msg
+       stx curmon
        jsr calc_hero_dmg
        jmp attack_monster
_ranged lda #60
        sta h_cool,x
        lda #SFX_SWING
        jsr sfx_play
        jsr calc_hero_dmg
        jsr find_ranged_target
        bcs +
        lda #<s_hitwall
        ldy #>s_hitwall
        jmp msg
+       stx curmon
        jmp attack_monster

; C=1 if hero X can attack now (for k_all)
hero_ready
        lda h_hp,x
        beq _no
        lda h_cool,x
        bne _no
        lda h_st,x
        cmp #4
        bcc _no
        ldy h_weapon,x
        lda it_kind,y
        cmp #K_RANGED
        beq _ranged
        cpx #2
        bcc +
        lda h_hp-2,x            ; behind a living hero
        bne _no
+       lda all_n
        beq _yes
        ldx p_dir
        lda p_x
        clc
        adc dir_dx,x
        sta tx
        lda p_y
        clc
        adc dir_dy,x
        sta ty
        jmp mon_at
_ranged lda all_n
        beq _yes
        jmp find_ranged_target
_yes    sec
        rts
_no     clc
        rts

; message "<hero name><string>"  (A/Y = string)
hero_msg
        sta tmp0
        sty tmp1
        jsr mb_clear
        ldx curhero
        jsr mb_hero
        lda tmp0
        ldy tmp1
        jsr mb_str
        jmp msg_push

calc_hero_dmg
        ldx curhero
        ldy h_weapon,x
        lda it_val,y
        bne +
        lda #2
+       sta tmp6
        lda h_str,x
        lsr
        clc
        adc #1
        jsr rndn
        clc
        adc tmp6
        sta dmg
        rts

attack_monster
        ldx curhero
        lda h_dex,x
        clc
        adc #70
        ldx curmon
        ldy m_type,x
        sec
        sbc mt_def,y
        sta tmp6
        lda #100
        jsr rndn
        cmp tmp6
        bcc damage_monster
        lda #<s_misses
        ldy #>s_misses
        jmp hero_msg

; curmon takes dmg from curhero
damage_monster
        jsr mb_clear
        ldx curhero
        jsr mb_hero
        lda #<s_hits
        ldy #>s_hits
        jsr mb_str
        ldx curmon
        lda m_type,x
        jsr mb_monname
        lda #<s_for
        ldy #>s_for
        jsr mb_str
        lda dmg
        jsr mb_num
        jsr msg_push
        lda #SFX_HIT
        jsr sfx_play
        ldx curmon
        lda #8
        sta m_flash,x
        lda #1
        sta redraw
        lda m_hp,x
        sec
        sbc dmg
        beq _kill
        bcc _kill
        sta m_hp,x
        rts
_kill   lda m_type,x
        sta tmp6
        lda #0
        sta m_type,x
        jsr mb_clear
        lda tmp6
        jsr mb_monname
        lda #<s_slain
        ldy #>s_slain
        jsr mb_str
        lda #7
        sta msgcolor
        jsr msg_push
        jsr mon_death
        jsr boss_dead           ; (boss.asm; keeps tmp6)
        ldy tmp6
        lda mt_xp,y
        ldx curhero
        jmp give_xp

; X = hero, A = xp
give_xp
        clc
        adc h_xpl,x
        sta h_xpl,x
        bcc +
        inc h_xph,x
+       ldy h_lvl,x
        lda #0
        sta tmp6
        sta tmp7
-       lda tmp6
        clc
        adc #40
        sta tmp6
        bcc +
        inc tmp7
+       dey
        bne -
        lda h_xph,x
        cmp tmp7
        bcc _no
        bne _up
        lda h_xpl,x
        cmp tmp6
        bcc _no
_up     inc h_lvl,x
        lda #6
        jsr rndn
        clc
        adc #5
        sta tmp6
        clc
        adc h_maxhp,x
        bcs +
        cmp #250
        bcc ++
+       lda #250
+       sta h_maxhp,x
        lda tmp6
        jsr heal_hero
        lda h_maxst,x
        clc
        adc #4
        bcs +
        sta h_maxst,x
+       inc h_str,x
        inc h_dex,x
        inc h_wis,x
        lda h_maxmp,x
        beq +
        clc
        adc #5
        bcs +
        sta h_maxmp,x
+       stx curhero
        jsr mb_clear
        ldx curhero
        jsr mb_hero
        lda #<s_levelup
        ldy #>s_levelup
        jsr mb_str
        ldx curhero
        lda h_lvl,x
        jsr mb_num
        lda #7
        sta msgcolor
        jsr msg_push
        lda #SFX_SPELL
        jsr sfx_next
        lda #1
        sta hudd
_no     rts

; first monster in a straight line ahead (up to 4 squares). C=1, X = monster
find_ranged_target
        lda p_x
        sta tx
        lda p_y
        sta ty
        lda #4
        sta tmp5
-       ldx p_dir
        lda tx
        clc
        adc dir_dx,x
        sta tx
        lda ty
        clc
        adc dir_dy,x
        sta ty
        ldx tx
        ldy ty
        jsr cellat
        and #$0f
        tax
        lda solidtab,x
        bne _none
        jsr mon_at
        bcs _found
        dec tmp5
        bne -
_none   clc
_found  rts

; ---------------------------------------------------------------------------
; magic
rune_key
        ldx runecount
        cpx #3
        bcs +
        sta runes,x
        inc runecount
        lda #1
        sta hudd
+       rts

clear_runes
        lda #0
        sta runecount
        sta runes
        sta runes+1
        sta runes+2
        lda #1
        sta hudd
        rts

cast
        lda runecount
        bne +
        rts
+       ldx p_caster
        stx curhero
        lda h_hp,x
        bne +
        jsr clear_runes
        lda #<s_isdead
        ldy #>s_isdead
        jmp hero_msg
+       lda h_cool,x
        beq +
        rts
+       ldy #0
_s      lda sp_r1,y
        cmp runes
        bne _nx
        lda sp_r2,y
        cmp runes+1
        bne _nx
        lda sp_r3,y
        cmp runes+2
        bne _nx
        jmp _found
_nx     iny
        cpy #NSPELL
        bne _s
        ldx curhero
        lda h_mp,x
        beq +
        dec h_mp,x
+       lda #20
        sta h_cool,x
        jsr clear_runes
        lda #SFX_BUMP
        jsr sfx_play
        lda #<s_fizzle
        ldy #>s_fizzle
        jmp msg
_found  sty spellid
        ldx curhero
        lda h_mp,x
        cmp sp_cost,y
        bcs +
        jsr clear_runes
        lda #<s_nomana
        ldy #>s_nomana
        jmp msg
+       sbc sp_cost,y
        sta h_mp,x
        lda #50
        sta h_cool,x
        jsr clear_runes
        jsr mb_clear
        ldx curhero
        jsr mb_hero
        lda #<s_casts
        ldy #>s_casts
        jsr mb_str
        ldx spellid
        lda sp_nlo,x
        ldy sp_nhi,x
        jsr mb_str
        lda #14
        sta msgcolor
        jsr msg_push
        lda #SFX_SPELL
        jsr sfx_play
        lda spellid
        asl
        tax
        lda sp_jmp+1,x
        pha
        lda sp_jmp,x
        pha
        rts

fx_firebolt
        ldx curhero
        lda h_wis,x
        jsr rndn
        clc
        adc #10
        sta dmg
        lda #8
        jsr flash
        jmp spell_ranged
fx_firestorm
        ldx curhero
        lda h_wis,x
        asl
        jsr rndn
        clc
        adc #22
        sta dmg
        lda #7
        jsr flash
        jmp spell_ranged
fx_frost
        ldx curhero
        lda h_wis,x
        lsr
        clc
        adc #1
        jsr rndn
        clc
        adc #7
        sta dmg
        lda #14
        jsr flash
        jsr spell_ranged
        bcc _fdone
        ldx curmon
        lda m_type,x
        beq _fdone
        lda m_timer,x
        clc
        adc #120
        bcc +
        lda #255
+       sta m_timer,x
_fdone  rts
spell_ranged
        jsr find_ranged_target
        bcs +
        lda #<s_hitwall
        ldy #>s_hitwall
        jsr msg
        clc
        rts
+       stx curmon
        jsr damage_monster
        sec
        rts
fx_glow lda #255
        sta p_light
        lda #1
        sta hudd
        jmp calc_light
fx_heal ldx #3
        lda #0
        sta tmp6
        lda #$ff
        sta tmp7
-       lda h_hp,x
        beq +
        lda h_maxhp,x
        sec
        sbc h_hp,x
        cmp tmp6
        bcc +
        sta tmp6
        stx tmp7
+       dex
        bpl -
        ldx tmp7
        bmi +
        ldy curhero
        lda h_wis,y
        jsr rndn
        clc
        adc #15
        jsr heal_hero
        lda #1
        sta hudd
+       rts
fx_healall
        ldx #3
-       lda h_hp,x
        beq +
        lda #12
        jsr heal_hero
+       dex
        bpl -
        lda #1
        sta hudd
        rts
fx_ward lda #60
        sta p_ward
        lda #1
        sta hudd
        rts
fx_nourish                      ; +60 food (about six minutes)
        lda p_food
        clc
        adc #60
        bcc +
        lda #255
+       sta p_food
        lda #1
        sta hudd
        rts
