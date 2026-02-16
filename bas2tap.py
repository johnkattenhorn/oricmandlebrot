#!/usr/bin/env python3
"""Convert Oric BASIC text to .tap tape image file.

Token values verified empirically from Oric Atmos ROM by
entering lines and dumping memory at $0501.
"""

import struct
import sys

# Oric Atmos BASIC token table (verified from memory dumps)
# Keywords are matched longest-first to avoid partial matches
KEYWORDS = {
    # Statements
    "END": 0x80,
    "EDIT": 0x81,
    "STORE": 0x82,
    "RECALL": 0x83,
    "TRON": 0x84,
    "TROFF": 0x85,
    "POP": 0x86,
    "PLOT": 0x87,
    "PULL": 0x88,
    "LORES": 0x89,
    "DOKE": 0x8A,
    "REPEAT": 0x8B,
    "UNTIL": 0x8C,
    "FOR": 0x8D,       # verified
    "LPRINT": 0x8E,
    "LLIST": 0x8F,
    "NEXT": 0x90,      # verified
    "DATA": 0x91,
    "INPUT": 0x92,
    "DIM": 0x93,
    "CLS": 0x94,
    "READ": 0x95,
    "LET": 0x96,
    "GOTO": 0x97,      # verified
    "RUN": 0x98,
    "IF": 0x99,        # verified
    "RESTORE": 0x9A,
    "GOSUB": 0x9B,
    "RETURN": 0x9C,
    "REM": 0x9D,       # verified
    "HIMEM": 0x9E,
    "GRAB": 0x9F,
    "RELEASE": 0xA0,
    "TEXT": 0xA1,      # verified
    "HIRES": 0xA2,     # verified
    "SHOOT": 0xA3,
    "EXPLODE": 0xA4,
    "ZAP": 0xA5,
    "PING": 0xA6,
    "SOUND": 0xA7,
    "MUSIC": 0xA8,
    "PLAY": 0xA9,
    "CURSET": 0xAA,    # verified
    "CURMOV": 0xAB,
    "DRAW": 0xAC,
    "CIRCLE": 0xAD,
    "PATTERN": 0xAE,
    "FILL": 0xAF,
    "CHAR": 0xB0,
    "PAPER": 0xB1,
    "INK": 0xB2,
    "STOP": 0xB3,
    "ON": 0xB4,
    "WAIT": 0xB5,
    "CLOAD": 0xB6,
    "CSAVE": 0xB7,
    "DEF": 0xB8,
    "POKE": 0xB9,
    "PRINT": 0xBA,
    "CONT": 0xBB,
    "LIST": 0xBC,
    "CLEAR": 0xBD,
    "GET": 0xBE,       # verified
    "CALL": 0xBF,
    "!": 0xC0,
    "NEW": 0xC1,
    "TAB(": 0xC2,
    "TO": 0xC3,        # verified
    "FN": 0xC4,
    "SPC(": 0xC5,
    "@": 0xC6,
    "AUTO": 0xC7,
    "ELSE": 0xC8,
    "THEN": 0xC9,      # verified
    "NOT": 0xCA,
    "STEP": 0xCB,
    "+": 0xCC,         # verified
    "-": 0xCD,         # verified
    "*": 0xCE,         # verified
    "/": 0xCF,         # verified
    "^": 0xD0,
    "AND": 0xD1,
    "OR": 0xD2,        # verified
    ">": 0xD3,         # verified
    "=": 0xD4,         # verified
    "<": 0xD5,
    "SGN": 0xD6,
    "INT": 0xD7,
    "ABS": 0xD8,
    "USR": 0xD9,
    "FRE": 0xDA,
    "POS": 0xDB,
    "HEX$(": 0xDC,
    "&": 0xDD,
    "SQR": 0xDE,
    "RND": 0xDF,
    "LN": 0xE0,
    "EXP": 0xE1,
    "COS": 0xE2,
    "SIN": 0xE3,
    "TAN": 0xE4,
    "ATN": 0xE5,
    "PEEK": 0xE6,
    "DEEK": 0xE7,
    "LOG": 0xE8,
    "LEN": 0xE9,
    "STR$(": 0xEA,
    "VAL": 0xEB,
    "ASC": 0xEC,
    "CHR$(": 0xED,
    "PI": 0xEE,
    "TRUE": 0xEF,
    "FALSE": 0xF0,
    "KEY$": 0xF1,
    "SCRN": 0xF2,
    "POINT": 0xF3,
    "LEFT$(": 0xF4,
    "RIGHT$(": 0xF5,
    "MID$(": 0xF6,
}

# Sort keywords longest-first to avoid partial matches (e.g., "TO" matching inside "STORE")
SORTED_KEYWORDS = sorted(KEYWORDS.items(), key=lambda x: -len(x[0]))

BASIC_START = 0x0501  # Oric Atmos BASIC program start address


def tokenize_line(text):
    """Tokenize a BASIC line (without line number)."""
    result = bytearray()
    i = 0
    in_string = False
    in_rem = False

    while i < len(text):
        ch = text[i]

        # Inside a string literal - don't tokenize
        if in_string:
            result.append(ord(ch))
            if ch == '"':
                in_string = False
            i += 1
            continue

        # After REM - rest of line is literal
        if in_rem:
            result.append(ord(ch))
            i += 1
            continue

        # Check for string start
        if ch == '"':
            in_string = True
            result.append(ord(ch))
            i += 1
            continue

        # Try to match a keyword
        upper_rest = text[i:].upper()
        matched = False
        for kw, token in SORTED_KEYWORDS:
            if upper_rest.startswith(kw):
                # Don't match keyword if preceded by a letter (e.g., "MI" shouldn't match "IF")
                # and don't match if followed by a letter (e.g., "TONES" shouldn't match "TO")
                # Exception: operators and special chars are always matched
                if kw.isalpha() and len(kw) > 1:
                    # Check char before: must not be alphanumeric
                    if i > 0 and text[i-1].isalpha():
                        continue
                    # Check char after: must not be alphanumeric
                    after_pos = i + len(kw)
                    if after_pos < len(text) and text[after_pos].isalpha():
                        continue
                result.append(token)
                if kw == "REM":
                    in_rem = True
                i += len(kw)
                matched = True
                break

        if not matched:
            result.append(ord(ch))
            i += 1

    return bytes(result)


def parse_basic(text):
    """Parse BASIC text into list of (line_number, tokenized_content)."""
    lines = []
    for raw_line in text.strip().split('\n'):
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        # Split line number from content
        parts = raw_line.split(None, 1)
        if not parts:
            continue
        try:
            line_num = int(parts[0])
        except ValueError:
            continue

        content = parts[1] if len(parts) > 1 else ""
        tokenized = tokenize_line(content)
        lines.append((line_num, tokenized))

    return lines


def build_program(lines):
    """Build the BASIC program memory image."""
    program = bytearray()
    addr = BASIC_START

    for line_num, content in lines:
        # Calculate next line address
        # Format: next_ptr(2) + line_num(2) + content + 0x00
        line_len = 2 + 2 + len(content) + 1
        next_addr = addr + line_len

        # Next line pointer (little-endian)
        program.append(next_addr & 0xFF)
        program.append((next_addr >> 8) & 0xFF)

        # Line number (little-endian)
        program.append(line_num & 0xFF)
        program.append((line_num >> 8) & 0xFF)

        # Tokenized content
        program.extend(content)

        # Line terminator
        program.append(0x00)

        addr = next_addr

    # End of program marker
    program.append(0x00)
    program.append(0x00)

    return bytes(program)


def make_tap(program_data, filename="PROGRAM", autorun=True):
    """Create a .tap file from program data."""
    start_addr = BASIC_START
    end_addr = start_addr + len(program_data) - 1

    tap = bytearray()

    # Sync bytes
    tap.extend([0x16, 0x16, 0x16, 0x24])

    # Two padding bytes
    tap.extend([0x00, 0x00])

    # File type: 0x00 = BASIC
    tap.append(0x00)

    # Autostart flag: 0x80 = auto, 0x00 = no auto, 0xC7 = machine code auto
    tap.append(0x80 if autorun else 0x00)

    # End address (high byte, low byte)
    tap.append((end_addr >> 8) & 0xFF)
    tap.append(end_addr & 0xFF)

    # Start address (high byte, low byte)
    tap.append((start_addr >> 8) & 0xFF)
    tap.append(start_addr & 0xFF)

    # Unused byte
    tap.append(0x00)

    # Filename (null-terminated)
    tap.extend(filename.encode('ascii')[:15])
    tap.append(0x00)

    # Program data
    tap.extend(program_data)

    return bytes(tap)


def bas2tap(input_path, output_path, filename=None, autorun=True):
    """Convert a .bas text file to .tap format."""
    with open(input_path, 'r') as f:
        text = f.read()

    if filename is None:
        filename = input_path.rsplit('/', 1)[-1].rsplit('.', 1)[0].upper()[:15]

    lines = parse_basic(text)
    program = build_program(lines)
    tap = make_tap(program, filename, autorun)

    with open(output_path, 'wb') as f:
        f.write(tap)

    print(f"Created {output_path}")
    print(f"  {len(lines)} BASIC lines")
    print(f"  Program: ${BASIC_START:04X}-${BASIC_START + len(program) - 1:04X} ({len(program)} bytes)")
    print(f"  TAP file: {len(tap)} bytes")
    print(f"  Autorun: {autorun}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} input.bas [output.tap]")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else input_path.rsplit('.', 1)[0] + '.tap'
    bas2tap(input_path, output_path)
