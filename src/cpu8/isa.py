"""Instruction set definition: the single source of truth shared by the emulator and assembler.

See docs/isa.md for the human-readable spec.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

RAM_SIZE = 16
WORD_MASK = 0xFF
ADDR_MASK = RAM_SIZE - 1


class Op(IntEnum):
    NOP = 0b0000
    LDA = 0b0001
    ADD = 0b0010
    SUB = 0b0011
    STA = 0b0100
    LDI = 0b0101
    JMP = 0b0110
    JC = 0b0111
    JZ = 0b1000
    OUT = 0b1110
    HLT = 0b1111


# Opcodes whose low nibble is meaningful. The assembler uses this to require an operand.
TAKES_OPERAND: frozenset[Op] = frozenset(
    {Op.LDA, Op.ADD, Op.SUB, Op.STA, Op.LDI, Op.JMP, Op.JC, Op.JZ}
)


@dataclass(frozen=True)
class Instruction:
    opcode: int  # raw 4-bit opcode (may be an unused value)
    operand: int  # raw 4-bit operand

    @property
    def op(self) -> Op | None:
        """The known operation, or None for an unused opcode (which acts as NOP)."""
        try:
            return Op(self.opcode)
        except ValueError:
            return None

    def __str__(self) -> str:
        op = self.op
        if op is None:
            return f"??? (0x{self.opcode:X})"
        if op in TAKES_OPERAND:
            return f"{op.name} {self.operand}"
        return op.name


def encode(op: Op, operand: int = 0) -> int:
    if not 0 <= operand <= 0xF:
        raise ValueError(f"operand {operand} does not fit in 4 bits")
    return (op << 4) | operand


def decode(byte: int) -> Instruction:
    return Instruction(opcode=(byte >> 4) & 0xF, operand=byte & 0xF)
