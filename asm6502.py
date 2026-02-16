#!/usr/bin/env python3
"""Mini two-pass 6502 assembler.

Supports the subset of opcodes needed for the Mandelbrot iteration routine.
Addressing modes: implied, accumulator, immediate, zero page, absolute, relative.
Directives: ORG, BYTE/DB, WORD/DW.
"""

import re
import sys

# Opcode table: mnemonic -> {addressing_mode: (opcode_byte, size)}
# Addressing modes:
#   IMP = implied, ACC = accumulator, IMM = immediate (#$nn),
#   ZP = zero page ($nn), ZPX = zero page,X ($nn,X), ZPY = zero page,Y ($nn,Y),
#   ABS = absolute ($nnnn), ABSX = absolute,X, ABSY = absolute,Y,
#   REL = relative (branches), IND = indirect (JMP only)
OPCODES = {
    "ADC": {"IMM": (0x69, 2), "ZP": (0x65, 2), "ZPX": (0x75, 2), "ABS": (0x6D, 3), "ABSX": (0x7D, 3), "ABSY": (0x79, 3)},
    "AND": {"IMM": (0x29, 2), "ZP": (0x25, 2), "ABS": (0x2D, 3)},
    "ASL": {"ACC": (0x0A, 1), "ZP": (0x06, 2), "ABS": (0x0E, 3)},
    "BCC": {"REL": (0x90, 2)},
    "BCS": {"REL": (0xB0, 2)},
    "BEQ": {"REL": (0xF0, 2)},
    "BMI": {"REL": (0x30, 2)},
    "BNE": {"REL": (0xD0, 2)},
    "BPL": {"REL": (0x10, 2)},
    "BVC": {"REL": (0x50, 2)},
    "BVS": {"REL": (0x70, 2)},
    "CLC": {"IMP": (0x18, 1)},
    "CLD": {"IMP": (0xD8, 1)},
    "CMP": {"IMM": (0xC9, 2), "ZP": (0xC5, 2), "ABS": (0xCD, 3)},
    "CPX": {"IMM": (0xE0, 2), "ZP": (0xE4, 2), "ABS": (0xEC, 3)},
    "CPY": {"IMM": (0xC0, 2), "ZP": (0xC4, 2), "ABS": (0xCC, 3)},
    "DEC": {"ZP": (0xC6, 2), "ABS": (0xCE, 3)},
    "DEX": {"IMP": (0xCA, 1)},
    "DEY": {"IMP": (0x88, 1)},
    "EOR": {"IMM": (0x49, 2), "ZP": (0x45, 2), "ABS": (0x4D, 3)},
    "INC": {"ZP": (0xE6, 2), "ABS": (0xEE, 3)},
    "INX": {"IMP": (0xE8, 1)},
    "INY": {"IMP": (0xC8, 1)},
    "JMP": {"ABS": (0x4C, 3), "IND": (0x6C, 3)},
    "JSR": {"ABS": (0x20, 3)},
    "LDA": {"IMM": (0xA9, 2), "ZP": (0xA5, 2), "ZPX": (0xB5, 2), "ABS": (0xAD, 3), "ABSX": (0xBD, 3), "ABSY": (0xB9, 3)},
    "LDX": {"IMM": (0xA2, 2), "ZP": (0xA6, 2), "ZPY": (0xB6, 2), "ABS": (0xAE, 3)},
    "LDY": {"IMM": (0xA0, 2), "ZP": (0xA4, 2), "ZPX": (0xB4, 2), "ABS": (0xAC, 3)},
    "LSR": {"ACC": (0x4A, 1), "ZP": (0x46, 2), "ABS": (0x4E, 3)},
    "NOP": {"IMP": (0xEA, 1)},
    "ORA": {"IMM": (0x09, 2), "ZP": (0x05, 2), "ABS": (0x0D, 3)},
    "PHA": {"IMP": (0x48, 1)},
    "PHP": {"IMP": (0x08, 1)},
    "PLA": {"IMP": (0x68, 1)},
    "PLP": {"IMP": (0x28, 1)},
    "ROL": {"ACC": (0x2A, 1), "ZP": (0x26, 2), "ABS": (0x2E, 3)},
    "ROR": {"ACC": (0x6A, 1), "ZP": (0x66, 2), "ABS": (0x6E, 3)},
    "RTS": {"IMP": (0x60, 1)},
    "RTI": {"IMP": (0x40, 1)},
    "SBC": {"IMM": (0xE9, 2), "ZP": (0xE5, 2), "ZPX": (0xF5, 2), "ABS": (0xED, 3), "ABSX": (0xFD, 3), "ABSY": (0xF9, 3)},
    "SEC": {"IMP": (0x38, 1)},
    "SED": {"IMP": (0xF8, 1)},
    "SEI": {"IMP": (0x78, 1)},
    "STA": {"ZP": (0x85, 2), "ZPX": (0x95, 2), "ABS": (0x8D, 3), "ABSX": (0x9D, 3), "ABSY": (0x99, 3)},
    "STX": {"ZP": (0x86, 2), "ABS": (0x8E, 3)},
    "STY": {"ZP": (0x84, 2), "ABS": (0x8C, 3)},
    "TAX": {"IMP": (0xAA, 1)},
    "TAY": {"IMP": (0xA8, 1)},
    "TSX": {"IMP": (0xBA, 1)},
    "TXA": {"IMP": (0x8A, 1)},
    "TXS": {"IMP": (0x9A, 1)},
    "TYA": {"IMP": (0x98, 1)},
    "CLI": {"IMP": (0x58, 1)},
}

BRANCH_MNEMONICS = {"BCC", "BCS", "BEQ", "BMI", "BNE", "BPL", "BVC", "BVS"}


def parse_value(s, labels=None):
    """Parse a numeric value or label reference. Returns int."""
    s = s.strip()
    if not s:
        raise ValueError("Empty value")

    # Handle expressions with + or - (e.g., LABEL+1)
    # Simple single-operator expressions only
    for op in ['+', '-']:
        if op in s[1:]:  # skip first char to allow negative numbers
            idx = s.index(op, 1)
            left = parse_value(s[:idx], labels)
            right = parse_value(s[idx+1:], labels)
            return left + right if op == '+' else left - right

    # Hex: $nn or $nnnn
    if s.startswith('$'):
        return int(s[1:], 16)
    # Hex: 0xnn
    if s.startswith('0x') or s.startswith('0X'):
        return int(s, 16)
    # Binary: %nnnnnnnn
    if s.startswith('%'):
        return int(s[1:], 2)
    # Decimal
    if s[0].isdigit() or (s[0] == '-' and len(s) > 1):
        return int(s)
    # Label reference
    if labels is not None and s in labels:
        return labels[s]
    # Unknown label - return placeholder
    # On pass 1 with labels dict: forward ref, use large value to force ABS mode
    # Without labels dict: legacy fallback
    if labels is None:
        return 0
    return 0xFFFF  # forward reference: force ABS sizing on pass 1


def parse_operand(operand_str, labels=None):
    """Parse operand and return (addressing_mode, value).

    Returns (mode, value) where mode is one of:
    IMP, ACC, IMM, ZP, ZPX, ZPY, ABS, ABSX, ABSY, REL, IND
    """
    s = operand_str.strip()

    if not s:
        return ("IMP", 0)

    # Accumulator
    if s.upper() == 'A':
        return ("ACC", 0)

    # Immediate: #$nn or #nn
    if s.startswith('#'):
        val = parse_value(s[1:], labels)
        return ("IMM", val & 0xFF)

    # Indirect: ($nnnn)
    if s.startswith('(') and s.endswith(')'):
        val = parse_value(s[1:-1], labels)
        return ("IND", val)

    # Indexed modes: $nn,X  $nn,Y  $nnnn,X  $nnnn,Y
    if ',' in s:
        parts = s.split(',')
        val = parse_value(parts[0], labels)
        reg = parts[1].strip().upper()
        if reg == 'X':
            if 0 <= val <= 0xFF:
                return ("ZPX", val)
            return ("ABSX", val)
        elif reg == 'Y':
            if 0 <= val <= 0xFF:
                return ("ZPY", val)
            return ("ABSY", val)

    # Plain value - could be ZP or ABS
    val = parse_value(s, labels)
    if 0 <= val <= 0xFF:
        return ("ZP", val)
    return ("ABS", val)


def assemble(source, verbose=False):
    """Two-pass assembler. Returns (origin, bytes)."""
    lines = source.split('\n')

    # Pre-process: strip comments, blank lines
    parsed = []
    for line_num, raw in enumerate(lines, 1):
        # Strip comments (;)
        line = raw.split(';')[0].strip()
        if not line:
            continue
        parsed.append((line_num, line))

    # Pass 1: collect labels, compute sizes
    labels = {}
    pc = 0x9800  # default origin
    origin = pc
    instructions = []

    for line_num, line in parsed:
        # Check for label (ends with :)
        label = None
        if ':' in line:
            parts = line.split(':', 1)
            # Only treat as label if left side is a valid identifier
            candidate = parts[0].strip()
            if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', candidate):
                label = candidate
                labels[label] = pc
                line = parts[1].strip()
                if not line:
                    continue

        # Check for constant assignment: LABEL = value
        if '=' in line:
            eq_pos = line.index('=')
            candidate = line[:eq_pos].strip()
            if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', candidate):
                val_str = line[eq_pos+1:].strip()
                labels[candidate] = parse_value(val_str, labels)
                continue

        # Check for directives
        upper = line.upper().split()
        directive = upper[0] if upper else ""

        if directive == "ORG" or directive == ".ORG":
            rest = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
            pc = parse_value(rest)
            origin = pc if not instructions else origin
            continue

        if directive in ("BYTE", "DB", ".BYTE", ".DB"):
            rest = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
            values = [v.strip() for v in rest.split(',')]
            size = len(values)
            instructions.append((line_num, "BYTE", values, pc))
            pc += size
            continue

        if directive in ("WORD", "DW", ".WORD", ".DW"):
            rest = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
            values = [v.strip() for v in rest.split(',')]
            size = len(values) * 2
            instructions.append((line_num, "WORD", values, pc))
            pc += size
            continue

        if not line:
            continue

        # Regular instruction
        parts = line.split(None, 1)
        mnemonic = parts[0].upper()
        operand_str = parts[1] if len(parts) > 1 else ""

        if mnemonic not in OPCODES:
            raise SyntaxError(f"Line {line_num}: Unknown mnemonic '{mnemonic}'")

        # Determine size (pass 1 - labels may not be resolved yet)
        if mnemonic in BRANCH_MNEMONICS:
            size = 2
            mode = "REL"
        elif not operand_str:
            if "IMP" in OPCODES[mnemonic]:
                size = 1
                mode = "IMP"
            elif "ACC" in OPCODES[mnemonic]:
                size = 1
                mode = "ACC"
            else:
                raise SyntaxError(f"Line {line_num}: {mnemonic} requires an operand")
        else:
            mode, _ = parse_operand(operand_str, labels)
            # Upgrade ZP to ABS if instruction doesn't support ZP
            if mode == "ZP" and "ZP" not in OPCODES[mnemonic] and "ABS" in OPCODES[mnemonic]:
                mode = "ABS"
            if mode not in OPCODES[mnemonic]:
                # Try upgrading ZP to ABS
                if mode == "ZP" and "ABS" in OPCODES[mnemonic]:
                    mode = "ABS"
                elif mode == "ZPX" and "ABSX" in OPCODES[mnemonic]:
                    mode = "ABSX"
                elif mode == "ZPY" and "ABSY" in OPCODES[mnemonic]:
                    mode = "ABSY"
                else:
                    raise SyntaxError(f"Line {line_num}: Invalid addressing mode {mode} for {mnemonic}")
            size = OPCODES[mnemonic][mode][1]

        instructions.append((line_num, mnemonic, operand_str, pc))
        pc += size

    # Pass 2: emit bytes with resolved labels
    output = bytearray()
    first_pc = None

    for line_num, mnemonic, operand_str, inst_pc in instructions:
        if first_pc is None:
            first_pc = inst_pc

        # Handle BYTE directive
        if mnemonic == "BYTE":
            for v in operand_str:  # operand_str is list of value strings
                val = parse_value(v, labels)
                output.append(val & 0xFF)
            continue

        # Handle WORD directive
        if mnemonic == "WORD":
            for v in operand_str:
                val = parse_value(v, labels)
                output.append(val & 0xFF)
                output.append((val >> 8) & 0xFF)
            continue

        # Branch instructions
        if mnemonic in BRANCH_MNEMONICS:
            opcode = OPCODES[mnemonic]["REL"][0]
            target = parse_value(operand_str, labels)
            offset = target - (inst_pc + 2)
            if offset < -128 or offset > 127:
                raise ValueError(f"Line {line_num}: Branch target out of range ({offset})")
            output.append(opcode)
            output.append(offset & 0xFF)
            continue

        # Regular instructions
        if not operand_str:
            if "IMP" in OPCODES[mnemonic]:
                output.append(OPCODES[mnemonic]["IMP"][0])
            elif "ACC" in OPCODES[mnemonic]:
                output.append(OPCODES[mnemonic]["ACC"][0])
            continue

        mode, val = parse_operand(operand_str, labels)

        # Handle mode upgrades for labels that resolved to >$FF
        if mode == "ZP" and val > 0xFF:
            mode = "ABS"
        if mode == "ZPX" and val > 0xFF:
            mode = "ABSX"
        if mode == "ZPY" and val > 0xFF:
            mode = "ABSY"

        if mode == "ZP" and "ZP" not in OPCODES[mnemonic] and "ABS" in OPCODES[mnemonic]:
            mode = "ABS"

        if mode not in OPCODES[mnemonic]:
            raise SyntaxError(f"Line {line_num}: Invalid addressing mode {mode} for {mnemonic}")

        opcode, size = OPCODES[mnemonic][mode]
        output.append(opcode)

        if size == 2:
            output.append(val & 0xFF)
        elif size == 3:
            output.append(val & 0xFF)
            output.append((val >> 8) & 0xFF)

    if first_pc is None:
        first_pc = origin

    if verbose:
        print(f"Assembled {len(instructions)} instructions")
        print(f"Origin: ${first_pc:04X}")
        print(f"Size: {len(output)} bytes")
        print(f"End: ${first_pc + len(output) - 1:04X}")
        print(f"Labels: {', '.join(f'{k}=${v:04X}' for k, v in sorted(labels.items()))}")

    return first_pc, bytes(output)


def assemble_file(path, verbose=False):
    """Assemble a file and return (origin, bytes)."""
    with open(path, 'r') as f:
        source = f.read()
    return assemble(source, verbose=verbose)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} input.s [-v]")
        sys.exit(1)

    verbose = "-v" in sys.argv
    origin, code = assemble_file(sys.argv[1], verbose=True)

    # Print hex dump
    print(f"\nHex dump (${origin:04X}):")
    for i in range(0, len(code), 16):
        addr = origin + i
        hexbytes = ' '.join(f'{b:02X}' for b in code[i:i+16])
        print(f"  ${addr:04X}: {hexbytes}")
