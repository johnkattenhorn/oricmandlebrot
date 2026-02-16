#!/usr/bin/env python3
"""Build pipeline for Mandelbrot assembly hybrid program.

1. Assembles mandel_asm.s into machine code bytes
2. Generates mandel_asm.bas with BASIC wrapper + DATA statements
3. Converts to mandel_asm.tap via bas2tap
"""

import os
import sys

# Add project dir to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from asm6502 import assemble_file
from bas2tap import bas2tap

ASM_SOURCE = os.path.join(os.path.dirname(__file__), "mandel_asm.s")
BAS_OUTPUT = os.path.join(os.path.dirname(__file__), "mandel_asm.bas")
TAP_OUTPUT = os.path.join(os.path.dirname(__file__), "mandel_asm.tap")

CODE_ADDR = 0x9800
PARAM_ADDR = 0x9A00


def generate_data_lines(code_bytes, start_line=500, bytes_per_line=16):
    """Generate BASIC DATA lines from machine code bytes."""
    lines = []
    for i in range(0, len(code_bytes), bytes_per_line):
        chunk = code_bytes[i:i+bytes_per_line]
        values = ",".join(str(b) for b in chunk)
        lines.append(f"{start_line + (i // bytes_per_line) * 10} DATA {values}")
    return lines


def generate_basic(code_bytes):
    """Generate the hybrid BASIC+assembly program."""
    n = len(code_bytes) - 1  # FOR I=0 TO N
    data_lines = generate_data_lines(code_bytes)

    basic = f"""\
10 REM ** MANDELBROT ASM **
15 HIMEM #97FF
20 HIRES
25 FOR I=0 TO {n}:READ B:POKE #{CODE_ADDR:04X}+I,B:NEXT
30 MI=20:SX=3.5/239:SY=2.5/199
35 POKE #{PARAM_ADDR + 4:04X},MI
40 FOR PY=99 TO 0 STEP -1
50 V=INT((PY*SY-1.25)*256):IF V<0 THEN V=V+65536
55 DOKE #{PARAM_ADDR + 2:04X},V
60 FOR PX=0 TO 239
70 V=INT((PX*SX-2.5)*256):IF V<0 THEN V=V+65536
75 DOKE #{PARAM_ADDR:04X},V
80 CALL #{CODE_ADDR:04X}
90 IT=PEEK(#{PARAM_ADDR + 5:04X})
100 IF IT>=MI THEN CURSET PX,PY,1:CURSET PX,199-PY,1
110 NEXT PX
120 NEXT PY
130 GET Z$:TEXT
"""

    for dl in data_lines:
        basic += dl + "\n"

    return basic


def main():
    print(f"Assembling {ASM_SOURCE}...")
    origin, code = assemble_file(ASM_SOURCE, verbose=True)

    if origin != CODE_ADDR:
        print(f"WARNING: Code origin ${origin:04X} != expected ${CODE_ADDR:04X}")

    print(f"\nGenerating {BAS_OUTPUT}...")
    basic_text = generate_basic(code)
    with open(BAS_OUTPUT, "w") as f:
        f.write(basic_text)
    print(f"  BASIC program written ({len(basic_text)} chars)")

    print(f"\nConverting to {TAP_OUTPUT}...")
    bas2tap(BAS_OUTPUT, TAP_OUTPUT, filename="MANDELASM")

    print("\nDone! Load mandel_asm.tap in Oricutron.")


if __name__ == "__main__":
    main()
