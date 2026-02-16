; ============================================================
; Mandelbrot iteration routine for Oric Atmos
; 6502 assembly, signed 8.8 fixed-point arithmetic
;
; Called from BASIC via CALL #9800
;
; Parameters (set by BASIC before CALL):
;   DOKE #9A00, INT(CR*256)   ; real part of C
;   DOKE #9A02, INT(CI*256)   ; imaginary part of C
;   POKE #9A04, maxiter       ; max iterations
;
; Result:
;   PEEK(#9A05)               ; iteration count
;
; Fixed-point 8.8 format:
;   16-bit signed, high byte = integer, low byte = fraction
;   1.0 = $0100, -2.5 = $FD80, 4.0 = $0400
;   Multiply two 8.8 values: 32-bit product, middle 2 bytes = 8.8
; ============================================================

    ORG $9800

; --- Zero page workspace ($50-$5F, saved/restored) ---
ZR_LO   = $50       ; Z real, fractional byte
ZR_HI   = $51       ; Z real, integer byte
ZI_LO   = $52       ; Z imaginary, fractional
ZI_HI   = $53       ; Z imaginary, integer
R2_LO   = $54       ; ZR*ZR result, fractional
R2_HI   = $55       ; ZR*ZR result, integer
I2_LO   = $56       ; ZI*ZI result, fractional
I2_HI   = $57       ; ZI*ZI result, integer
M_AL    = $58       ; multiply operand A, low
M_AH    = $59       ; multiply operand A, high
M_SIGN  = $5A       ; multiply result sign (bit 7)
M_TMP   = $5B       ; scratch byte
PROD_0  = $5C       ; 32-bit product, byte 0 (LSB)
PROD_1  = $5D       ; 32-bit product, byte 1
PROD_2  = $5E       ; 32-bit product, byte 2
PROD_3  = $5F       ; 32-bit product, byte 3 (MSB)

; --- Parameter block (absolute addresses) ---
CR_LO   = $9A00
CR_HI   = $9A01
CI_LO   = $9A02
CI_HI   = $9A03
MAXITER = $9A04
RESULT  = $9A05

; ============================================================
; MANDEL - Entry point
; ============================================================
MANDEL:
    ; Save zero page $50-$5F to stack
    LDX #$00
SAVE_ZP:
    LDA $50,X
    PHA
    INX
    CPX #$10
    BNE SAVE_ZP

    ; Initialize Z = 0 + 0i
    LDA #$00
    STA ZR_LO
    STA ZR_HI
    STA ZI_LO
    STA ZI_HI

    ; Iteration counter in Y register
    LDY #$00

; ============================================================
; Main iteration loop: Z = Z^2 + C
; ============================================================
ITER_LOOP:
    ; --- R2 = ZR * ZR ---
    LDA ZR_LO
    STA M_AL
    LDA ZR_HI
    STA M_AH
    LDA ZR_LO
    LDX ZR_HI
    JSR MULTIPLY
    LDA PROD_1
    STA R2_LO
    LDA PROD_2
    STA R2_HI

    ; --- I2 = ZI * ZI ---
    LDA ZI_LO
    STA M_AL
    LDA ZI_HI
    STA M_AH
    LDA ZI_LO
    LDX ZI_HI
    JSR MULTIPLY
    LDA PROD_1
    STA I2_LO
    LDA PROD_2
    STA I2_HI

    ; --- Escape test: R2 + I2 >= 4.0? ---
    CLC
    LDA R2_LO
    ADC I2_LO
    LDA R2_HI
    ADC I2_HI
    BCS DONE
    CMP #$04
    BCS DONE

    ; --- Max iterations test ---
    CPY MAXITER
    BCS DONE

    ; --- ZI_new = 2 * ZR * ZI + CI ---
    LDA ZR_LO
    STA M_AL
    LDA ZR_HI
    STA M_AH
    LDA ZI_LO
    LDX ZI_HI
    JSR MULTIPLY
    ; Double the 8.8 result
    ASL PROD_1
    ROL PROD_2
    ; Add CI
    CLC
    LDA PROD_1
    ADC CI_LO
    STA ZI_LO
    LDA PROD_2
    ADC CI_HI
    STA ZI_HI

    ; --- ZR_new = R2 - I2 + CR ---
    SEC
    LDA R2_LO
    SBC I2_LO
    STA ZR_LO
    LDA R2_HI
    SBC I2_HI
    STA ZR_HI
    CLC
    LDA ZR_LO
    ADC CR_LO
    STA ZR_LO
    LDA ZR_HI
    ADC CR_HI
    STA ZR_HI

    ; --- Next iteration ---
    INY
    JMP ITER_LOOP

; ============================================================
; DONE - Store result and restore zero page
; ============================================================
DONE:
    STY RESULT

    ; Restore zero page $5F..$50 (reverse order from stack)
    LDX #$0F
REST_ZP:
    PLA
    STA $50,X
    DEX
    BPL REST_ZP

    RTS

; ============================================================
; MULTIPLY - Signed 16x16 -> 32-bit multiply
;
; Input:  M_AL:M_AH  = operand A (set by caller)
;         A = B low, X = B high (passed in registers)
; Output: PROD_0..PROD_3 = 32-bit product (little-endian)
;         8.8 result in PROD_1 (frac) : PROD_2 (int)
; Preserves: Y register
; ============================================================
MULTIPLY:
    STA PROD_0
    STX PROD_1

    ; Result sign = A_sign XOR B_sign
    LDA M_AH
    EOR PROD_1
    STA M_SIGN

    ; Absolute value of A
    LDA M_AH
    BPL A_POS
    SEC
    LDA #$00
    SBC M_AL
    STA M_AL
    LDA #$00
    SBC M_AH
    STA M_AH
A_POS:

    ; Absolute value of B (in PROD_0:PROD_1)
    LDA PROD_1
    BPL B_POS
    SEC
    LDA #$00
    SBC PROD_0
    STA PROD_0
    LDA #$00
    SBC PROD_1
    STA PROD_1
B_POS:

    ; Clear upper 16 bits of 32-bit accumulator
    LDA #$00
    STA PROD_2
    STA PROD_3

    ; Unsigned 16x16 multiply: shift-and-add, 16 iterations
    ; Multiplier in PROD_0:PROD_1 (shifts out rightward)
    ; Multiplicand in M_AL:M_AH
    ; Result accumulates in PROD_2:PROD_3 (high word)
    ; After 16 shifts, full product is in PROD_0:PROD_1:PROD_2:PROD_3
    LDX #$10
MUL_LOOP:
    ; Test low bit of multiplier
    LDA PROD_0
    LSR A
    BCC MUL_NOADD
    ; Add multiplicand to upper 16 bits
    CLC
    LDA PROD_2
    ADC M_AL
    STA PROD_2
    LDA PROD_3
    ADC M_AH
    STA PROD_3
MUL_NOADD:
    ; Shift entire 32-bit register right by 1
    ; Carry from add (or 0 if no add) shifts into MSB
    ROR PROD_3
    ROR PROD_2
    ROR PROD_1
    ROR PROD_0
    DEX
    BNE MUL_LOOP

    ; Apply sign: negate if operand signs differed
    LDA M_SIGN
    BPL MUL_DONE
    ; Negate PROD_0:PROD_1:PROD_2 (skip PROD_3, we only need middle bytes)
    SEC
    LDA #$00
    SBC PROD_0
    ; don't store PROD_0, just propagate borrow
    LDA #$00
    SBC PROD_1
    STA PROD_1
    LDA #$00
    SBC PROD_2
    STA PROD_2
MUL_DONE:
    RTS
