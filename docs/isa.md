# Instruction Set Architecture

This is the spec for the 8-bit breadboard CPU (Ben Eater SAP-1 design, with flags register).
The emulator, assembler, and compiler must all follow this document.
The machine-readable version is `src/cpu8/isa.py`.

## Machine overview

| Component        | Width  | Notes                                              |
|------------------|--------|----------------------------------------------------|
| RAM              | 16 × 8 | Shared by program and data (von Neumann)           |
| Program counter  | 4 bits | Wraps from 15 to 0                                 |
| A register       | 8 bits | Accumulator                                        |
| B register       | 8 bits | Holds the ALU's second operand                     |
| Output register  | 8 bits | Drives the 7-segment display                       |
| Flags            | 2 bits | `C` (carry) and `Z` (zero)                         |

## Instruction format

Every instruction is exactly one byte:

```
 7   6   5   4   3   2   1   0
[  opcode (4)  ][ operand (4)  ]
```

The operand is a RAM address (0–15) or, for `LDI`, a 4-bit immediate value.

## Instructions

| Opcode | Mnemonic | Operand | Effect                                  | Flags |
|--------|----------|---------|-----------------------------------------|-------|
| `0000` | `NOP`    | –       | Do nothing                              | –     |
| `0001` | `LDA`    | addr    | `A ← RAM[addr]`                         | –     |
| `0010` | `ADD`    | addr    | `B ← RAM[addr]; A ← A + B`              | C, Z  |
| `0011` | `SUB`    | addr    | `B ← RAM[addr]; A ← A − B`              | C, Z  |
| `0100` | `STA`    | addr    | `RAM[addr] ← A`                         | –     |
| `0101` | `LDI`    | imm     | `A ← imm` (0–15)                        | –     |
| `0110` | `JMP`    | addr    | `PC ← addr`                             | –     |
| `0111` | `JC`     | addr    | `if C: PC ← addr`                       | –     |
| `1000` | `JZ`     | addr    | `if Z: PC ← addr`                       | –     |
| `1001`–`1101` | — | –      | Unused. Behaves as `NOP` (empty microcode) | –  |
| `1110` | `OUT`    | –       | `OUT ← A`                               | –     |
| `1111` | `HLT`    | –       | Stop the clock                          | –     |

## Flag semantics

Only `ADD` and `SUB` update the flags. Every other instruction leaves them unchanged.

- **Z** is set when the 8-bit result is `0`.
- **C** is the carry out of bit 7 of the adder.
  - `ADD`: `C = 1` when `A + B > 255`.
  - `SUB` is computed as `A + (~B) + 1` (two's complement), so `C = 1` means
    **no borrow**, i.e. `A ≥ B` treated as unsigned. This is the reverse of x86, where carry means borrow.

All arithmetic wraps modulo 256.

## Execution model

Each instruction is fetched (`MI ← PC`, then `IR ← RAM`, `PC ← PC + 1`) and then executed.
On the hardware each instruction takes 5 micro-steps (T0–T4). The emulator runs one whole
instruction per `step()`.

At power-on, all registers, flags, and the PC are `0`.
