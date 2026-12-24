; ===========================================================================
;  SAVE - the saved game, the file DDSAVE on the SD card
; ===========================================================================
; The file is "DD", a version byte, the sum of the data bytes, then the state
; block (state_start up to save_end). It is put together in banked RAM, and
; read back after saving to be sure. Loading checks it before anything in the
; game changes.

SV_DATA = $a004
        .cerror state_end - state_start + 256 > KEYS - SV_DATA, "the save is too long"
SV_VER  = 3                     ; and 4 for a random dungeon

        .enc "none"
sv_name .text "@:DDSAVE"        ; @: replaces the old file
sv_nlen = * - sv_name
        .enc "game"
sv_len  .word 0
sv_sum  .byte 0
sv_cur  .byte 0                 ; the bank in use

; k_save body: C=1 if it failed
sv_save jsr sv_len_of
        lda #<state_start
        sta ptr0
        lda #>state_start
        sta ptr0+1
        jsr sv_ptr1
        lda #SAVE_BANK
        sta RAM_BANK
        stz sv_sum
_copy   lda (ptr0)
        sta (ptr1)
        clc
        adc sv_sum
        sta sv_sum
        inc ptr0
        bne +
        inc ptr0+1
+       jsr sv_step
        bne _copy
        lda #"D" + 64
        sta $a000
        sta $a001
        lda rd_on
        clc
        adc #SV_VER
        sta $a002
        lda sv_sum
        sta $a003
        lda #sv_nlen
        ldx #<sv_name
        ldy #>sv_name
        jsr SETNAM
        lda #1
        ldx #8
        ldy #1
        jsr SETLFS
        lda #<$a000
        sta ptr0
        lda #>$a000
        sta ptr0+1
        ldx ptr1                ; ptr1 = the end
        ldy ptr1+1
        lda #ptr0
        jsr BSAVE
        lda #MAIN_BANK
        sta RAM_BANK
        bcs _fail
        jsr sv_len_of           ; read it back
        lda sv_sum
        pha
        lda sv_len
        pha
        lda sv_len+1
        pha
        lda #SAVE_BANK
        jsr sv_fetch
        pla
        eor sv_len+1
        sta tmp0
        pla
        eor sv_len
        ora tmp0
        sta tmp0
        pla
        bcs _fail
        eor sv_sum
        ora tmp0
        bne _fail
        clc
        rts
_fail   sec
        rts

; C=0 and the save loaded; C=1 and A/Y = the message if not
sv_load lda #SAVE_BANK
        jsr sv_fetch
        bcc +
        cmp #0
        beq _bad
        lda #<s_nosave
        ldy #>s_nosave
        sec
        rts
_bad    lda #<s_badsave
        ldy #>s_badsave
        sec
        rts
+       lda #<state_start
        sta ptr0
        lda #>state_start
        sta ptr0+1
        jsr sv_ptr1
        lda #SAVE_BANK
        sta RAM_BANK
        lda $a002
        sec
        sbc #SV_VER
        sta rd_on
-       lda (ptr1)
        sta (ptr0)
        inc ptr0
        bne +
        inc ptr0+1
+       jsr sv_step
        bne -
        lda #MAIN_BANK
        sta RAM_BANK
        clc
        rts

; the file -> bank A, checked: C=0, sv_len and sv_sum; or C=1 and A = 0 if it
; is damaged, 1 if there is none
sv_fetch
        sta sv_cur
        sta RAM_BANK
        stz $a000               ; nothing left over from before
        lda #sv_nlen - 2
        ldx #<(sv_name + 2)
        ldy #>(sv_name + 2)
        jsr SETNAM
        jsr load_hdrless
        bcs _none
        txa                     ; X/Y = the end
        sec
        sbc #<SV_DATA
        sta sv_len
        tya
        sbc #>SV_DATA
        sta sv_len+1
        lda sv_cur
        sta RAM_BANK
        lda sv_len+1
        bmi _dam
        ora sv_len
        beq _dam
        lda sv_len+1            ; not longer than the state block
        cmp #>(state_end - state_start + 256)
        bcs _dam
        lda $a000
        cmp #"D" + 64
        bne _dam
        cmp $a001
        bne _dam
        lda $a002
        cmp #SV_VER
        beq +
        cmp #SV_VER + 1
        bne _dam
        lda SV_DATA + (rd_sver - state_start)
        cmp #RD_VER             ; its levels would come out differently
        bne _dam
+
        lda $a003
        sta sv_sum
        lda sv_len
        pha
        lda sv_len+1
        pha
        jsr sv_ptr1
        stz tmp0
-       lda (ptr1)
        clc
        adc tmp0
        sta tmp0
        jsr sv_step
        bne -
        pla
        sta sv_len+1
        pla
        sta sv_len
        lda tmp0
        cmp sv_sum
        bne _dam
        lda #MAIN_BANK
        sta RAM_BANK
        clc
        rts
_dam    lda #0
        bra +
_none   lda #1
+       ldx #MAIN_BANK
        stx RAM_BANK
        sec
        rts

sv_ptr1 lda #<SV_DATA
        sta ptr1
        lda #>SV_DATA
        sta ptr1+1
        rts

; ptr1 + 1, sv_len - 1; Z set at the end
sv_step inc ptr1
        bne +
        inc ptr1+1
+       lda sv_len
        bne +
        dec sv_len+1
+       dec sv_len
        lda sv_len
        ora sv_len+1
        rts

; sv_len = the state block's length up to save_end
sv_len_of
        jsr save_end
        txa
        sec
        sbc #<state_start
        sta sv_len
        tya
        sbc #>state_start
        sta sv_len+1
        rts
