; RC5 COL64 machine patch (MACRO-11 mnemonics; build_rc5.py is authoritative linker).
; All addresses/constants octal. Full image ASM is word-based and byte reproducible.
COL64   = 57
        .ASECT
        .= 103002
        CLR R0
        CMPB R0,45
        SBC R0
        TST 212
        BEQ ROW0
        COM R0
ROW0:   BR ROW
NEXT:   JSR PC,111434
ROW:    MOVB (R1),R4
        TSTB @#COL64
        BEQ RAW
        ASLB R4
        BISB (R1),R4
        BICB #125,R4
RAW:    INC R1
        XOR R0,R4
        MOVB R4,(R3)
        SOB R2,NEXT
        BR MONOEND
; Fixed disabled-EMT entry at 103062 / 103064 remains untouched.
        .= 103066
MONOEND:JMP 106756
; Actual command dispatch byte at 104437: 230 -> entry 104714.
        .= 104437
        .BYTE (104714-104430)/2
        .= 104714
        COMB @#COL64
        RTS PC
; 105252 BEQ 104710 (existing half-delay tail)
        .= 105252
        BEQ 104710
        .END
