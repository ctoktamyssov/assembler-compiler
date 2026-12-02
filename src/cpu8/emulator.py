"""Instruction-level emulator for the 8-bit breadboard CPU."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from cpu8.isa import ADDR_MASK, RAM_SIZE, WORD_MASK, Instruction, Op, decode


@dataclass
class CPU:
    ram: list[int] = field(default_factory=lambda: [0] * RAM_SIZE)
    a: int = 0
    b: int = 0
    pc: int = 0
    out: int = 0
    carry: bool = False
    zero: bool = False
    halted: bool = False
    cycles: int = 0
    outputs: list[int] = field(default_factory=list)  # every value ever written by OUT

    @classmethod
    def from_program(cls, program: Iterable[int]) -> CPU:
        data = list(program)
        if len(data) > RAM_SIZE:
            raise ValueError(f"program is {len(data)} bytes; RAM holds only {RAM_SIZE}")
        for i, byte in enumerate(data):
            if not 0 <= byte <= WORD_MASK:
                raise ValueError(f"byte {i} = {byte} is not 8-bit")
        return cls(ram=data + [0] * (RAM_SIZE - len(data)))

    def step(self) -> Instruction:
        """Fetch, decode, and execute one instruction. Returns the instruction executed."""
        if self.halted:
            raise RuntimeError("CPU is halted")

        instr = decode(self.ram[self.pc])
        self.pc = (self.pc + 1) & ADDR_MASK
        self.cycles += 1
        arg = instr.operand

        match instr.op:
            case Op.LDA:
                self.a = self.ram[arg]
            case Op.ADD:
                self.b = self.ram[arg]
                self._alu(self.a + self.b)
            case Op.SUB:
                self.b = self.ram[arg]
                # Hardware subtracts by adding the two's complement: A + ~B + 1.
                self._alu(self.a + (~self.b & WORD_MASK) + 1)
            case Op.STA:
                self.ram[arg] = self.a
            case Op.LDI:
                self.a = arg
            case Op.JMP:
                self.pc = arg
            case Op.JC:
                if self.carry:
                    self.pc = arg
            case Op.JZ:
                if self.zero:
                    self.pc = arg
            case Op.OUT:
                self.out = self.a
                self.outputs.append(self.a)
            case Op.HLT:
                self.halted = True
            case Op.NOP | None:
                pass  # unused opcodes have empty microcode, so they act as NOP

        return instr

    def _alu(self, raw: int) -> None:
        self.carry = raw > WORD_MASK
        self.a = raw & WORD_MASK
        self.zero = self.a == 0

    def run(self, max_steps: int = 10_000) -> int:
        """Run until HLT or max_steps. Returns the number of steps executed."""
        steps = 0
        while not self.halted and steps < max_steps:
            self.step()
            steps += 1
        return steps

    def state_line(self) -> str:
        flags = ("C" if self.carry else "-") + ("Z" if self.zero else "-")
        return (
            f"PC={self.pc:2d}  A={self.a:3d} ({self.a:08b})  B={self.b:3d}  "
            f"OUT={self.out:3d}  {flags}"
        )
