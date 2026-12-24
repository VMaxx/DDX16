; ===========================================================================
;  DATA - tables, strings and screen pages
; ===========================================================================

ylo     .byte <(range(32) * 32)
yhi     .byte >(range(32) * 32)

dir_dx  .byte 0, 1, 0, $ff
dir_dy  .byte $ff, 0, 1, 0

;            FL WA DC DO LK SD SU PI PL SW TE FO SH FK GC WR
passP   .byte 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0
passM   .byte 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0
solidtab .byte 0, 1, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1, 1, 1, 1, 1

compass .text "NESW"

; ---------------------------------------------------------------------------
; heroes
hname   .text "HALDORSKARA ELWEN ZORIAN"
hi_hp   .byte 60, 70, 45, 35
hi_st   .byte 60, 70, 55, 40
hi_mp   .byte 0, 0, 10, 40
hi_str  .byte 14, 16, 10, 6
hi_dex  .byte 10, 8, 16, 9
hi_wis  .byte 3, 2, 6, 16
hi_weapon .byte 1, 1, 23, 24       ; dagger, dagger, sling, wand: better ones are found
class_lo .byte <c_fighter, <c_barb, <c_ranger, <c_mage
class_hi .byte >c_fighter, >c_barb, >c_ranger, >c_mage
c_fighter .null "FIGHTER"
c_barb  .null "BARBARIAN"
c_ranger .null "RANGER"
c_mage  .null "MAGE"
pack_init .byte 7, 8, 10, 14, 0, 0, 0, 0, 0, 0, 0, 0

; ---------------------------------------------------------------------------
; monsters: tables generated from monsters/*.txt
        .include "../gen/monsters.asm"

; ---------------------------------------------------------------------------
; items
; one entry per item in ITEMS (tools\build_data.py), in the same order
;          -  DAG SWD AXE MAC STF BOW TOR APL BRD WAT IKY GKY SKY RED BLU LEA CHN HRT CHS OPN LIF DKY SLG WND
it_kind .byte 0,  1,  1,  1,  1,  1,  2,  9,  4,  4,  5,  6,  6,  6,  7,  8,  3,  3, 10, 12, 13, 11,  6,  2,  2
it_val  .byte 0,  4,  7, 10,  6,  3,  6,255, 40, 90,100,  1,  2,  0, 35, 25,  2,  4,  0,  0,  0,  0,  3,  4,  3    ; (a key: the door it opens)
it_nlo  .byte <s_none,<i1,<i2,<i3,<i4,<i5,<i6,<i7,<i8,<i9,<i10,<i11,<i12,<i13,<i14,<i15,<i16,<i17,<i18,<i19,<i20,<i21,<i22,<i23,<i24
it_nhi  .byte >s_none,>i1,>i2,>i3,>i4,>i5,>i6,>i7,>i8,>i9,>i10,>i11,>i12,>i13,>i14,>i15,>i16,>i17,>i18,>i19,>i20,>i21,>i22,>i23,>i24
s_none  .null "-"
i1      .null "DAGGER"
i2      .null "SWORD"
i3      .null "AXE"
i4      .null "MACE"
i5      .null "STAFF"
i6      .null "BOW"
i7      .null "TORCH"
i8      .null "APPLE"
i9      .null "BREAD"
i10     .null "WATERSKIN"
i11     .null "IRON KEY"
i12     .null "GOLD KEY"
i13     .null "SKULL KEY"
i14     .null "RED VIAL"
i15     .null "BLUE VIAL"
i16     .null "LEATHERS"
i17     .null "CHAINMAIL"
i18     .null "HEARTSTONE"
i19     .null "CHEST"
i20     .null "OPEN CHEST"
i21     .null "SCROLL"
i22     .null "DRAGON KEY"
i23     .null "SLING"
i24     .null "WAND"
kind_nlo .byte <s_none,<k1,<k2,<k3,<k4,<k5,<k6,<k7,<k8,<k9,<k10,<k11
kind_nhi .byte >s_none,>k1,>k2,>k3,>k4,>k5,>k6,>k7,>k8,>k9,>k10,>k11
k1      .null "WEAPON"
k2      .null "RANGED"
k3      .null "ARMOR"
k4      .null "FOOD"
k5      .null "DRINK"
k6      .null "KEY"
k7      .null "HEALS"
k8      .null "MANA"
k9      .null "LIGHT"
k10     .null "RELIC"
k11     .null "REVIVES"

; ---------------------------------------------------------------------------
; spells. runes: 1 EMBER(Z) 2 TIDE(X) 3 STONE(C) 4 GALE(V) 5 DAWN(B) 6 MEND(N)
NSPELL = 8
sp_r1   .byte 1, 1, 2, 5, 6, 6, 3, 6
sp_r2   .byte 4, 4, 4, 0, 0, 5, 6, 2
sp_r3   .byte 0, 3, 0, 0, 0, 0, 0, 0
sp_cost .byte 6,15, 5, 4, 5,12, 8,10
sp_nlo  .byte <sp0,<sp1,<sp2,<sp3,<sp4,<sp5,<sp6,<sp7
sp_nhi  .byte >sp0,>sp1,>sp2,>sp3,>sp4,>sp5,>sp6,>sp7
sp_jmp  .word fx_firebolt-1, fx_firestorm-1, fx_frost-1, fx_glow-1
        .word fx_heal-1, fx_healall-1, fx_ward-1, fx_nourish-1
sp0     .null "FIREBOLT"
sp1     .null "FIRESTORM"
sp2     .null "FROST SHARD"
sp3     .null "GLOW"
sp4     .null "MEND"
sp5     .null "GREAT MEND"
sp6     .null "STONEWARD"
sp7     .null "NOURISH"

; ---------------------------------------------------------------------------
; sound effects: STEP BUMP SWING HIT HURT SPELL DOOR PICK DIE TELE CLICK,
; SWITCH LOCKED CHLOCK CHEST GATE UNLOCK DROP FOUNT SHRINE ARROW GAS
; 22 built-in effects (SFX_ in main.asm), then the monsters' attack sounds
; (SFX_MON on, from the "sound:" lines in monsters\*.txt: gen\monsters.asm)
SFX_MON = 22
sfx_f   .byte $06,$03,$30,$10,$08,$10,$04,$28,$14,$08,$40,$40,$03,$03,$04,$04,$04,$04,$28,$10,$50,$1c, msfx_f
sfx_wv  .byte $80,$80,$80,$80,$20,$10,$40,$10,$20,$10,$40,$40,$80,$80,$40,$40,$40,$40,$10,$10,$80,$80, msfx_wv
sfx_ad  .byte $03,$05,$06,$08,$08,$28,$0a,$06,$0c,$2a,$02,$02,$05,$05,$0a,$0a,$0a,$0a,$06,$28,$05,$0b, msfx_ad
sfx_dur .byte 3,6,8,8,12,30,20,8,40,40,3,3,6,6,20,20,20,20,8,30,8,40, msfx_dur
sfx_sw  .byte $00,$00,$fa,$fe,$ff,$02,$00,$04,$ff,$03,$00,$00,$00,$00,$00,$00,$00,$00,$04,$02,$f8,$00, msfx_sw

; ---------------------------------------------------------------------------
; messages
s_wake      .null "THE PARTY AWAKENS."
s_rest      .null "THE PARTY RESTS. PRESS A KEY TO WAKE."
s_welcome   .null "WELCOME TO THE DEEPS OF VARGHUL."
s_welcome2  .null "FIND THE HEARTSTONE. PRESS H FOR HELP."
s_descend   .null "YOU DESCEND THE STAIRS."
s_ascend    .null "YOU CLIMB THE STAIRS."
s_fall      .null "THE FLOOR GIVES WAY! YOU FALL!"
s_lcdown    .null "DESCENDING"
s_lcup      .null "CLIMBING"
s_lcfall    .null "FALLING!"
s_lclev     .null "LEVEL "
s_stairsdn  .null "STAIRS LEAD DOWN. WALK INTO THEM."
s_stairsup  .null "STAIRS LEAD UP. WALK INTO THEM."
s_gate      .null "THE GATE WILL NOT BUDGE."
s_locked    .null "THE DOOR IS LOCKED."
s_unlock    .null "THE KEY TURNS. THE DOOR SWINGS OPEN."
s_fount     .null "COOL WATER REFRESHES THE PARTY."
s_shrine    .null "THE SHRINE GLOWS. YOUR WOUNDS CLOSE."
s_gateup    .null "SOMEWHERE A GATE GRINDS OPEN."
s_gatedn    .null "SOMEWHERE A GATE SLAMS SHUT."
s_tele      .null "THE WORLD SHIMMERS AROUND YOU."
s_yousee    .null "HERE: "
s_and       .null " AND "
s_comma     .null ", "
s_more      .null " MORE"
s_nothing   .null "THERE IS NOTHING HERE."
s_chopen    .null "THE CHEST OPENS."
s_chkey     .null "THE KEY TURNS. THE CHEST OPENS."
s_chlock    .null "LOCKED. IT NEEDS THE "
s_chempty   .null "THE CHEST IS EMPTY."
s_packfull  .null "THE PACK IS FULL."
s_taken     .null "TAKEN: "
s_starving  .null "THE PARTY IS STARVING!"
s_thirsty   .null "THE PARTY IS PARCHED!"
s_dies      .null " HAS DIED!"
s_hits      .null " HITS "
s_for       .null " FOR "
s_arrow     .null "AN ARROW HITS "
s_dodge     .null " DODGES AN ARROW!"
s_gas       .null "POISON GAS! USE RED VIALS OR A SHRINE."
            .fill (* & $ff) > $100 - 23 ? $100 - (* & $ff) : 0  ; keep the three on one page
s_right     .null " RIGHT>"
s_behind    .null " BEHIND"
s_left      .null " <LEFT"
s_side_lo   .byte <s_right, <s_behind, <s_left
            .cerror (>s_right) != (>s_left), "side hint strings cross a page"
s_isdead    .null " IS DEAD."
s_tired     .null " IS TOO TIRED."
s_cantreach .null " CANNOT REACH."
s_swings    .null " SWINGS AT AIR."
s_hitwall   .null "THE ATTACK HITS NOTHING."
s_misses    .null " MISSES."
s_slain     .null " IS SLAIN!"
s_levelup   .null " REACHES LEVEL "
s_fizzle    .null "THE RUNES FIZZLE."
s_nomana    .null "NOT ENOUGH MANA."
s_casts     .null " CASTS "
s_savq      .null "SAVE GAME? (Y/N)"
s_loadq     .null "LOAD SAVED GAME? (Y/N)"
s_cancel    .null "CANCELLED."
s_working   .null "SAVING..."
s_saved     .null "GAME SAVED."
s_loaded    .null "GAME LOADED."
s_saverr    .null "SAVE FAILED!"
s_nosave    .null "THERE IS NO SAVED GAME."
s_badsave   .null "THE SAVED GAME IS DAMAGED."
s_face      .null " FACE:"
s_depth     .null " LV"
s_tagrest   .null "REST"
s_tagward   .null "WARD"
s_tagnone   .null "    "
s_hp        .null "HP"
s_st        .null " ST"
s_mp        .null " MP"
s_empty     .null "-"
s_which     .null "WHICH HERO? (1-4)"
s_whichpad  .null " OR UP/DOWN AND B"
s_invpad    .null "B:USE A:EQUIP X:DROP Y:TAKE START:EXIT"
s_cantuse   .null "YOU CANNOT USE THAT. PRESS A KEY."
s_notdead   .null "ONLY FOR A FALLEN HERO. PRESS A KEY."
s_rises     .null " RISES AGAIN!"
s_lv        .null " LV"
s_xp        .null "XP"
s_str       .null "S"
s_dex       .null " D"
s_wis       .null " W"
s_wpn       .null "W:"
s_arm       .null "A:"


; ---------------------------------------------------------------------------
; full-screen pages: row, col, colour, text, 0 ... $ff
page_title
        .byte 2, 11, 7
        .null "D A R K D E L V E"
        .byte 4, 7, 12
        .null "A DUNGEON CRAWL FOR THE X16"
        .byte 7, 1, 15
        .null "FAR BELOW THE RUINED KEEP OF VARGHUL,"
        .byte 8, 1, 15
        .null "THE HEARTSTONE BURNS IN THE DEEP FORGE."
        .byte 9, 1, 15
        .null "LEAD FOUR HEROES DOWN THROUGH TWELVE"
        .byte 10, 1, 15
        .null "LEVELS OF DARKNESS AND CLAIM IT."
        .byte 12, 0, 13         ; ~ swaps red (keys) and green (text)
        .null "~W S / CRSR~     STEP FORWARD / BACK"
        .byte 13, 0, 13
        .null "~A D~            STEP LEFT / RIGHT"
        .byte 14, 0, 13
        .null "~Q E / CRSR L R~ TURN"
        .byte 15, 0, 13
        .null "~SPACE~ OPEN/USE~     G~ PICK UP"
        .byte 16, 0, 13
        .null "~1-4~   HERO ATTACKS~ I~ INVENTORY"
        .byte 17, 0, 13
        .null "~F1-F7~ PICK CASTER~  R~ REST"
        .byte 18, 0, 13
        .null "~ZXCVBN~RUNES~ RETURN~CAST~ DEL~CLEAR"
        .byte 19, 0, 13
        .null "~K~SAVE~ L~LOAD~ H~HELP AND SPELLS"
        .byte 20, 0, 13
        .null "~PAD: B~USE~ A~ATTACK~ Y~PICK UP~ X~REST"
        .byte 21, 0, 13
        .null "~L R~STEP~ START~INVENTORY~ SELECT~HELP"
        .byte 22, 2, 7
        .null "SPACE/B: NEW GAME  L: LOAD  H: HELP"
        .byte 24, 4, 11
        .null "AN ORIGINAL GAME - DARKDELVE X16"
        .byte $ff

page_help
        .byte 0, 12, 7
        .null "RUNES AND SPELLS"
        .byte 2, 2, 10, 64, 0
        .byte 2, 4, 15
        .null "Z  EMBER"
        .byte 3, 2, 10, 65, 0
        .byte 3, 4, 15
        .null "X  TIDE"
        .byte 4, 2, 10, 66, 0
        .byte 4, 4, 15
        .null "C  STONE"
        .byte 2, 21, 10, 67, 0
        .byte 2, 23, 15
        .null "V  GALE"
        .byte 3, 21, 10, 68, 0
        .byte 3, 23, 15
        .null "B  DAWN"
        .byte 4, 21, 10, 69, 0
        .byte 4, 23, 15
        .null "N  MEND"
        .byte 6, 2, 13
        .null "SPELL        RUNES    MANA"
        .byte 7, 2, 15
        .null "FIREBOLT     Z V        6"
        .byte 8, 2, 15
        .null "FIRESTORM    Z V C     15"
        .byte 9, 2, 15
        .null "FROST SHARD  X V        5"
        .byte 10, 2, 15
        .null "GLOW         B          4"
        .byte 11, 2, 15
        .null "MEND         N          5"
        .byte 12, 2, 15
        .null "GREAT MEND   N B       12"
        .byte 13, 2, 15
        .null "STONEWARD    C N        8"
        .byte 14, 2, 15
        .null "NOURISH      N X       10"
        .byte 16, 1, 12
        .null "PICK A CASTER WITH F1/F3/F5/F7, TYPE"
        .byte 17, 1, 12
        .null "THE RUNES, THEN PRESS RETURN. MAGES"
        .byte 18, 1, 12
        .null "AND RANGERS HAVE MANA; IT REGROWS."
        .byte 19, 1, 12
        .null "HEROES 3 AND 4 CANNOT REACH IN MELEE"
        .byte 20, 1, 12
        .null "WHILE THE HERO IN FRONT IS ALIVE."
        .byte 21, 1, 12
        .null "KEEP FOOD, WATER AND LIGHT TOPPED UP."
        .byte 23, 13, 7
        .null "PRESS ANY KEY"
        .byte $ff

page_inv
        .byte 0, 1, 7
        .null "PACK"
        .byte 0, 22, 7
        .null "HEROES"
        .byte 15, 1, 15
        .null "ON THE FLOOR:"
        .byte 21, 1, 15
        .null "FOOD"
        .byte 21, 11, 15
        .null "WATER"
        .byte 22, 1, 12
        .null "W/S OR CRSR: SELECT"
        .byte 23, 1, 13
        .null "U:USE E:EQUIP D:DROP T:TAKE I:EXIT"
        .byte $ff

page_dead
        .byte 8, 8, 2
        .null "YOUR PARTY HAS PERISHED."
        .byte 10, 4, 12
        .null "THE DARK CLAIMS FOUR MORE SOULS."
        .byte 15, 6, 15
        .null "PRESS SPACE OR B TO CONTINUE"
        .byte $ff

page_open
        .byte 17, 6, 7
        .null "RANDOM DUNGEONS ARE NOW OPEN"
        .byte 18, 3, 7
        .null "ON THE TITLE PAGE: EACH ONE IS NEW."
        .byte $ff
s_random .null "R: RANDOM DUNGEON"

page_win
        .byte 5, 8, 7
        .null "THE HEARTSTONE IS YOURS!"
        .byte 8, 2, 15
        .null "ITS WARMTH FLOODS THE DEEP FORGE AS"
        .byte 9, 2, 15
        .null "YOUR HEROES CLIMB BACK INTO THE LIGHT."
        .byte 11, 2, 15
        .null "THE DEEPS OF VARGHUL ARE CONQUERED."
        .byte 15, 12, 13
        .null "CONGRATULATIONS!"
        .byte 20, 6, 15
        .null "PRESS SPACE OR B TO CONTINUE"
        .byte $ff
