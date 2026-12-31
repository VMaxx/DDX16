; ===========================================================================
;  DARKDELVE X16
;  The Commander X16 version of DarkDelve 64 (see x16.asm for how it works).
;  Assemble with 64tass (see build.ps1).
; ===========================================================================
        .cpu "65c02"

; text encoding: plain uppercase ASCII -> C64 screen codes
        .enc "game"
        .cdef " ?", 32
        .cdef "AZ", 1
        .cdef "~~", 31             ; print: a space that swaps red and green
        .include "x16.inc"         ; memory map, hardware, KERNAL

; cell types (low nibble of a map byte)
T_FLOOR  = 0
T_WALL   = 1
T_DOORC  = 2
T_DOORO  = 3
T_LOCKED = 4
T_STDN   = 5
T_STUP   = 6
T_PIT    = 7
T_PLATE  = 8
T_SWITCH = 9
T_TELE   = 10
T_FOUNT  = 11
T_SHRINE = 12
T_FAKE   = 13
T_GATEC  = 14
T_WRIT   = 15
F_GATE   = $10
F_UP     = $10                  ; on a switch: its lever is up
F_EXPL   = $80

; item kinds
K_NONE   = 0
K_WEAPON = 1
K_RANGED = 2
K_ARMOR  = 3
K_FOOD   = 4
K_DRINK  = 5
K_KEY    = 6
K_HEAL   = 7
K_MANA   = 8
K_LIGHT  = 9
K_RELIC  = 10
K_REVIVE = 11                   ; life scroll: a dead hero back at 1/4 of max HP
K_CHEST  = 12                   ; closed chest: G opens it (kinds from here on stay put)
K_OPENCH = 13

IT_HEART = 18
IT_CHEST = 19
IT_OPENCH = 20

NOBJ  = 160                     ; items in the whole game, 16 kept for dropping (up to 255)
NMON  = 200                     ; monsters in the whole game (up to 255)
PACKN = 12

; sound effects
SFX_STEP  = 0
SFX_BUMP  = 1
SFX_SWING = 2
SFX_HIT   = 3
SFX_HURT  = 4
SFX_SPELL = 5
SFX_DOOR  = 6
SFX_PICK  = 7
SFX_DIE   = 8
SFX_TELE  = 9
SFX_CLICK = 10
SFX_SWITCH = 11
SFX_LOCKED = 12                 ; a locked door, without its key
SFX_CHLOCK = 13                 ; and a locked chest
SFX_CHEST = 14
SFX_GATE  = 15
SFX_UNLOCK = 16
SFX_DROP  = 17
SFX_FOUNT = 18
SFX_SHRINE = 19
SFX_ARROW = 20                  ; the traps
SFX_GAS  = 21
SFX_DEATH = 48                  ; + monster type - 1: its death, only as a recording

; ---------------------------------------------------------------------------
; zero page: $22-$7f and $a9-$ff are free on the X16 (no BASIC, no maths library)
tmp0     = $22
tmp1     = $23
tmp2     = $24
tmp3     = $25
tmp4     = $26
tmp5     = $27
ptr0     = $28
ptr1     = $2a
fptr     = $30
bptr     = $32
cptr     = $34
tptr0    = $36
tptr1    = $38
mptr     = $3a
frame    = $3c
irqphase = $3d
fullscreen = $3e
curcolor = $3f
frow     = $40
fnrows   = $41
fcol     = $42
fn       = $43
shade    = $44
dark     = $45
sptr     = $46
prow     = $48
pcol     = $49
pcolor   = $4a
scrptr   = $4b
colptr   = $4d
rngA     = $4f
rngB     = $50
cp       = $51
scrhi    = $53
mul_a    = $54
mul_b    = $55
rsx      = $56
tx       = $57
ty       = $58
curmon   = $59
curhero  = $5a
fidx     = $5b
ctype    = $5c
mdx      = $5d
mdy      = $5e
adx      = $5f
ady      = $60
sfx_timer = $61
sfx_freq = $62
sfx_sweep = $63
sfx_wave = $64
redraw   = $65
hudd     = $66
lastframe = $67
levbase  = $68
vx       = $69
vy       = $6a
fx       = $6b
fy       = $6c
rx       = $6d
ry       = $6e
vgi      = $6f
bx       = $70
by       = $71
mblen    = $72
flash_t  = $73
secc     = $74
resting  = $75
light    = $76
monvis   = $77
dmg      = $78
tmp6     = $79
tmp7     = $7a
tcell    = $7b
mbf      = $7c
mbt      = $7d
mbc      = $7e
hdx      = $7f
msgcolor = $a9
nticks   = $aa
invsel   = $ab
secs     = $ac
foodc    = $ad
waterc   = $ae
runecount = $af
spellid  = $b0
pnum     = $b1
pflag    = $b2
fn0      = $b3
fpar     = $b4
fxs      = $b5
mmforce  = $b6
mm_lx    = $b7
mm_ly    = $b8
mm_ld    = $b9
mm_ll    = $ba
ibest    = $cb          ; 3 bytes: nearest depth per column (-1, 0, +1)
idx      = $d1
idy      = $d2
mf_on    = $d7             ; music.asm: 1 while a song plays, 2 as it fades

; ---------------------------------------------------------------------------
        .weak
TEST = 0                        ; 1: plays a key script (tools\test.ps1)
TRYLEVEL = 0                    ; build.ps1 -Level n: a new game starts there
        .endweak
        * = $0801
        .word (+), 2026
        .null $9e, format("%d", start)
+       .word 0

        .cerror TBUF < SID + $20 || TBUF > $07c0, "TBUF"
        .include "x16.asm"         ; start-up, interrupt, VERA, sound

; ---------------------------------------------------------------------------
; main game loop
game_loop
-       lda frame
        sec
        sbc lastframe
        beq -
        sta nticks
        lda stept               ; time until the next step
        sec
        sbc nticks
        bcs +
        lda #0
+       sta stept
        lda rept
        sec
        sbc nticks
        bcs +
        lda #0
+       sta rept
        lda nticks
        cmp #5
        bcc +
        lda #4
+       sta nticks
        lda frame
        sta lastframe
-       jsr tick
        dec nticks
        bne -
        jsr game_key            ; keyboard, else joystick
        beq +
        jsr handle_key
+       jsr animate
        lda redraw
        beq +
        jsr render
+       lda hudd
        beq +
        jsr draw_hud
+       jsr check_dead
        jmp game_loop

; the fountain, shrine and teleporter have two pictures (cast.asm)
ANIM_TIME = 25                  ; for so long each, in 1/50 s
animate lda frame
        sec
        sbc anim_t
        cmp #ANIM_TIME
        bcc _r
        lda frame
        sta anim_t
        lda anim
        eor #16
        sta anim
        lda anim_on
        beq _r
        sta redraw
_r      rts
anim_t  .byte 0

; The party's pace. The C64 needs 12 frames to draw the view after a step or a
; turn, and that is all that slows the party down there. Here the next one waits
; until as much time has passed. Keys typed meanwhile are kept in order, but a
; held key counts only once, so that the party stops when it is let go.
STEP_TIME = 12                  ; in 1/50 s
REP_TIME = 6                    ; the same key again within this time: it is held
KEYQ = 4

game_key                        ; A = next key to handle or 0 (Z set when none)
        jsr getin
        beq _next
        ldy rept
        ldx #REP_TIME
        stx rept
        ldx keyq_n
        beq _put
        cpx #KEYQ
        bcs _next               ; full
        cmp keyq-1,x
        bne _put
        jsr is_step
        bne +
        cpy #0
        bne _next
+       ldx keyq_n
_put    sta keyq,x
        inc keyq_n
_next   lda keyq_n
        beq _none
        lda keyq
        jsr is_step
        bne _take
        ldx stept
        bne _wait
_take   pha
        ldx #0
-       lda keyq+1,x
        sta keyq,x
        inx
        cpx #KEYQ-1
        bne -
        dec keyq_n
        pla
        rts
_wait   lda #0
_none   rts

is_step ldx #NSTEP-1            ; Z set when A is a key for a step or turn (A kept)
-       cmp keytab,x
        beq +
        dex
        bpl -
+       rts

stept   .byte 0
rept    .byte 0
keyq_n  .byte 0
keyq    .fill KEYQ, 0

; key dispatch -------------------------------------------------------------
handle_key
        .if TEST                ; $c0 + n: moves stay at picture n, 0: no more
        cmp #$c0
        bcc +
        cmp #$cc
        bcs +
        and #$0f
        sta gl_hold
        rts
+
        .endif
        ldx resting
        beq +
        ldx #0
        stx resting
        lda #<s_wake
        ldy #>s_wake
        jsr msg
        lda #1
        sta hudd
        rts
+       ldx #0
-       cmp keytab,x
        beq +
        inx
        cpx #NKEYS
        bne -
        rts
+       lda keyhi,x
        pha
        lda keylo,x
        pha
        rts

keytab  .byte $57,$91,$53,$11,$41,$44,$51,$9d,$45,$1d
        .byte $31,$32,$33,$34,$85,$86,$87,$88
        .byte $5a,$58,$43,$56,$42,$4e,$0d,$14
        .byte $20,$47,$49,$52,$4b,$4c,$48,KEY_ALL,$50
NKEYS = * - keytab
NSTEP = 10                      ; the first ones move or turn the party
keyaddr = [k_fwd, k_fwd, k_back, k_back, k_sleft, k_sright, k_tleft, k_tleft, k_tright, k_tright, k_atk1, k_atk2, k_atk3, k_atk4, k_c1, k_c2, k_c3, k_c4, k_r1, k_r2, k_r3, k_r4, k_r5, k_r6, cast, clear_runes, interact, do_get, inventory, k_rest, k_save, k_load, help_screen, k_all, k_glide]
keylo   .byte <(keyaddr-1)
keyhi   .byte >(keyaddr-1)

k_fwd   lda #0
        jmp do_move
k_back  lda #2
        jmp do_move
k_sleft lda #3
        jmp do_move
k_sright lda #1
        jmp do_move
k_tleft dec p_dir
        jmp +
k_tright inc p_dir
+       lda p_dir
        and #3
        sta p_dir
        lda #STEP_TIME
        sta stept
        lda #1
        sta redraw
        sta hudd
        rts
k_atk1  ldx #0
        jmp hero_attack
k_atk2  ldx #1
        jmp hero_attack
k_atk3  ldx #2
        jmp hero_attack
k_atk4  ldx #3
        jmp hero_attack
; every hero who can attacks, front row first. Once one has, the others only do
; if there is still something to hit.
k_all   ldx #0
        stx all_n
-       stx all_h
        jsr hero_ready
        bcc +
        ldx all_h
        jsr hero_attack
        inc all_n
+       ldx all_h
        inx
        cpx #4
        bne -
        rts
k_glide lda gl_off              ; gliding on or off (glide.asm)
        eor #1
        sta gl_off
        ora gl_none
        beq +
        lda #<s_glide0
        ldy #>s_glide0
        jmp msg
+       lda #<s_glide1
        ldy #>s_glide1
        jmp msg
s_glide0 .null "GLIDING IS OFF."
s_glide1 .null "GLIDING IS ON."
all_n   .byte 0
all_h   .byte 0
k_c1    lda #0
        beq setcaster
k_c2    lda #1
        bne setcaster
k_c3    lda #2
        bne setcaster
k_c4    lda #3
setcaster
        sta p_caster
        lda #1
        sta hudd
        rts
k_r1    lda #1
        jmp rune_key
k_r2    lda #2
        jmp rune_key
k_r3    lda #3
        jmp rune_key
k_r4    lda #4
        jmp rune_key
k_r5    lda #5
        jmp rune_key
k_r6    lda #6
        jmp rune_key
k_rest  lda #1
        sta resting
        sta hudd
        lda #<s_rest
        ldy #>s_rest
        jmp msg

; ---------------------------------------------------------------------------
        .include "render.asm"
        .include "things.asm"
        .include "boss.asm"
        .include "game.asm"
        .include "ui.asm"
        .include "music.asm"
        .include "intro.asm"
        .include "level.asm"
        .include "random.asm"
        .include "save.asm"
        .include "data.asm"
        .include "cast.asm"
        .include "glide.asm"
        .include "../gen/cast.asm"
        .include "../gen/geom_low.asm"
        .include "../gen/levels.asm"
        .include "../gen/art.asm"
        .include "../gen/datadir.asm"

; ---------------------------------------------------------------------------
; data that lives in banked RAM. It is assembled here, and tools\pack_data.py
; moves it from the program into DDDATA.BIN.
low_end
bank2   .logical $a000
        .include "../gen/geom_map.asm"
        .include "../gen/glyphs.asm"
        .include "../gen/font.asm"
        .include "glide2.asm"
        .include "../gen/glide.asm"
        .cerror * > $c000, format("bank 2 full: %d too many", * - $c000)
        .endlogical
bank_end

; ---------------------------------------------------------------------------
; work buffers (not saved), from the end of the program up
        .virtual low_end
VIEWBUF .fill 1024              ; the splash colours,
LEVBUF  = VIEWBUF               ; a level file is loaded here, then unpacked
cgrid   .fill GEND + 1          ; cast.asm: what is on each square in sight,
colh    .fill 384               ; wall heights in the two views (cgrid and colh are gm_code too)
zbuf    .fill 192               ; and in the one being drawn
cgf     .fill 2
cgr     .fill 2
cgi     .fill 1
cgd     .fill 1
cgn     .fill 1
bgbank  .fill 1
sp_kind .fill 17                ; pits, plates, ... on the current ray
sp_near .fill 17
sp_far  .fill 17
tcyc    .fill 3                 ; (test builds)
; scratch buffers in the free page range $0400-$07ff
        .virtual $0400
vg      .fill 44
runes   .fill 3
s_d     .fill 15                ; things.asm: distance, 255 = empty
s_x     .fill 15                ; middle
s_dy    .fill 15                ; moved down
s_pic   .fill 15                ; picture
s_fl    .fill 15                ; not 0: flashing
th_s    .fill 1
th_at   .fill 1
th_d    .fill 1
th_col  .fill 1
th_i    .fill 1
th_x    .fill 1
th_xh   .fill 1
th_w    .fill 1                 ; the picture's width,
th_sw   .fill 1                 ; the sprite's, and its height
th_sh   .fill 1
th_step .fill 1
th_v    .fill 1
th_c    .fill 1
th_n    .fill 1
th_k    .fill 1
th_fl   .fill 1
th_lim  .fill 1
msgbuf  .fill 40
lvmon   .fill LVMON             ; the current level's monster slots
lvmon_n .fill 1
mu_i    .fill 1
mski    .fill 1
tr_i    .fill 1                 ; run_trigger: entry being done
tr_k    .fill 1                 ; and its gate action
atk_t   .fill 1                 ; frames left of an attack picture
atk_m   .fill 1                 ; the monster showing it
mus_bank .fill 1                ; music.asm
mus_loop .fill 1
mus_wait .fill 1
mus_top .fill 2
mus_topb .fill 1
mus_vib .fill 1
mus_t   .fill 1
mus_u   .fill 1
mu_patch .fill 8                ; FM voices: instrument, pan
mu_pan  .fill 8
mu_wave .fill 16                ; PSG voices: from the song, in its order
mu_a    .fill 16
mu_d    .fill 16
mu_s    .fill 16
mu_r    .fill 16
mu_p    .fill 16
mu_flo  .fill 16                ; and what they are doing
mu_fhi  .fill 16
mu_elo  .fill 16
mu_ehi  .fill 16
mu_est  .fill 16                ; 0 release, 1 attack, 2 decay and sustain
mu_atn  .fill 16
        .cerror * > VIC, "$0400-$06ff full"
        .endv
LVMON   = 32                    ; most monsters on one level
lvmask  .fill 128               ; the current level's seeable cells, 1 bit each

; ---------------------------------------------------------------------------
; game state (saved to disk as one block)
state_start
lv_seen .fill NLEV              ; level visited: its objects and monsters are in
lv_door .fill NLEV * MAXDOOR    ; door and gate cells, in map order
o_type  .fill NOBJ
o_lvl   .fill NOBJ
o_x     .fill NOBJ
o_y     .fill NOBJ
m_type  .fill NMON
m_lvl   .fill NMON
m_x     .fill NMON
m_y     .fill NMON
m_hp    .fill NMON
m_timer .fill NMON
m_flash .fill NMON
h_hp    .fill 4
h_maxhp .fill 4
h_st    .fill 4
h_maxst .fill 4
h_mp    .fill 4
h_maxmp .fill 4
h_str   .fill 4
h_dex   .fill 4
h_wis   .fill 4
h_lvl   .fill 4
h_xpl   .fill 4
h_xph   .fill 4
h_weapon .fill 4
h_armor .fill 4
h_cool  .fill 4
h_flash .fill 4
pack    .fill PACKN
p_lvl   .fill 1
p_x     .fill 1
p_y     .fill 1
p_dir   .fill 1
p_food  .fill 1
p_water .fill 1
p_light .fill 1
p_ward  .fill 1
p_caster .fill 1
h_pois  .fill 4                 ; HP the poison still takes
ht_done .fill NHID + 1          ; hidden traps that have gone off
LVX_RD  = 4 + NLEV * 128        ; (a random dungeon needs more: random.asm)
lv_expl .fill LVX_TOTAL > LVX_RD ? LVX_TOTAL : LVX_RD ; explored bits of seeable cells, level by level
                                ; (last: a save ends after the deepest visited)
state_end
        .cerror * > $9f00, "program too large"
        .endv
