from pathlib import Path

import pytest

from cpu8.emulator import CPU
from cpu8.isa import Op, decode, encode
from cpu8.loader import load_program, parse_hex

EXAMPLES = Path(__file__).parent.parent / "examples"


def cpu_with(*program: int, data: dict[int, int] | None = None) -> CPU:
    cpu = CPU.from_program(program)
    for addr, value in (data or {}).items():
        cpu.ram[addr] = value
    return cpu


# --- encoding ---------------------------------------------------------------


def test_encode_decode_roundtrip() -> None:
    byte = encode(Op.ADD, 15)
    assert byte == 0x2F
    instr = decode(byte)
    assert instr.op is Op.ADD and instr.operand == 15
    assert str(instr) == "ADD 15"


def test_encode_rejects_wide_operand() -> None:
    with pytest.raises(ValueError):
        encode(Op.LDA, 16)


# --- individual instructions ------------------------------------------------


def test_lda() -> None:
    cpu = cpu_with(encode(Op.LDA, 15), data={15: 42})
    cpu.step()
    assert cpu.a == 42 and cpu.pc == 1


def test_ldi() -> None:
    cpu = cpu_with(encode(Op.LDI, 7))
    cpu.step()
    assert cpu.a == 7


def test_sta() -> None:
    cpu = cpu_with(encode(Op.LDI, 9), encode(Op.STA, 15))
    cpu.run(2)
    assert cpu.ram[15] == 9


def test_add_loads_b_and_sets_no_flags_when_small() -> None:
    cpu = cpu_with(encode(Op.LDI, 5), encode(Op.ADD, 15), data={15: 10})
    cpu.run(2)
    assert (cpu.a, cpu.b, cpu.carry, cpu.zero) == (15, 10, False, False)


def test_add_overflow_sets_carry_and_wraps() -> None:
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.ADD, 15), data={14: 200, 15: 100})
    cpu.run(2)
    assert cpu.a == 44 and cpu.carry and not cpu.zero


def test_add_exact_wrap_to_zero_sets_both_flags() -> None:
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.ADD, 15), data={14: 255, 15: 1})
    cpu.run(2)
    assert cpu.a == 0 and cpu.carry and cpu.zero


def test_sub_no_borrow_sets_carry() -> None:
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.SUB, 15), data={14: 10, 15: 3})
    cpu.run(2)
    assert cpu.a == 7 and cpu.carry and not cpu.zero


def test_sub_equal_sets_zero_and_carry() -> None:
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.SUB, 15), data={14: 3, 15: 3})
    cpu.run(2)
    assert cpu.a == 0 and cpu.carry and cpu.zero


def test_sub_borrow_clears_carry_and_wraps() -> None:
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.SUB, 15), data={14: 3, 15: 5})
    cpu.run(2)
    assert cpu.a == 254 and not cpu.carry and not cpu.zero


@pytest.mark.parametrize("a", [0, 1, 31, 32, 33, 100, 255])
@pytest.mark.parametrize("b", [0, 1, 32, 64, 255])
def test_sub_matches_unsigned_math(a: int, b: int) -> None:
    # Values around bit 5 (32) are included on purpose, to compare against the hardware bug.
    cpu = cpu_with(encode(Op.LDA, 14), encode(Op.SUB, 15), data={14: a, 15: b})
    cpu.run(2)
    assert cpu.a == (a - b) % 256
    assert cpu.carry == (a >= b)


def test_flags_unchanged_by_non_alu_instructions() -> None:
    cpu = cpu_with(encode(Op.LDI, 0), encode(Op.STA, 15), encode(Op.OUT))
    cpu.carry, cpu.zero = True, False
    cpu.run(3)
    assert cpu.carry and not cpu.zero


def test_jmp() -> None:
    cpu = cpu_with(encode(Op.JMP, 9))
    cpu.step()
    assert cpu.pc == 9


@pytest.mark.parametrize(("op", "flag"), [(Op.JC, "carry"), (Op.JZ, "zero")])
@pytest.mark.parametrize("taken", [True, False])
def test_conditional_jumps(op: Op, flag: str, taken: bool) -> None:
    cpu = cpu_with(encode(op, 9))
    setattr(cpu, flag, taken)
    cpu.step()
    assert cpu.pc == (9 if taken else 1)


def test_out_records_value() -> None:
    cpu = cpu_with(encode(Op.LDI, 3), encode(Op.OUT), encode(Op.LDI, 4), encode(Op.OUT))
    cpu.run(4)
    assert cpu.out == 4 and cpu.outputs == [3, 4]


def test_hlt_stops_run() -> None:
    cpu = cpu_with(encode(Op.HLT), encode(Op.LDI, 5))
    assert cpu.run() == 1
    assert cpu.halted and cpu.a == 0
    with pytest.raises(RuntimeError):
        cpu.step()


@pytest.mark.parametrize("opcode", [0b1001, 0b1010, 0b1011, 0b1100, 0b1101])
def test_unused_opcodes_are_nop(opcode: int) -> None:
    cpu = cpu_with(opcode << 4 | 0xF)
    cpu.step()
    assert cpu.pc == 1 and cpu.a == 0


def test_pc_wraps_at_16() -> None:
    cpu = cpu_with(encode(Op.JMP, 15))  # RAM[15] is 0 = NOP
    cpu.run(2)
    assert cpu.pc == 0


def test_run_respects_max_steps() -> None:
    cpu = cpu_with(encode(Op.JMP, 0))
    assert cpu.run(max_steps=50) == 50
    assert not cpu.halted


def test_program_too_large() -> None:
    with pytest.raises(ValueError):
        CPU.from_program([0] * 17)


# --- loader -----------------------------------------------------------------


def test_parse_hex_with_comments_and_origin() -> None:
    ram = parse_hex("1E 2F  # code\n@15\n0A\n")
    assert ram[0:2] == [0x1E, 0x2F] and ram[15] == 0x0A and len(ram) == 16


# --- whole programs ---------------------------------------------------------


def run_example(name: str, max_steps: int = 10_000) -> CPU:
    cpu = CPU.from_program(load_program(EXAMPLES / name))
    cpu.run(max_steps)
    return cpu


def test_example_add() -> None:
    cpu = run_example("add.hex")
    assert cpu.halted and cpu.outputs == [42]


def test_example_multiply() -> None:
    cpu = run_example("multiply.hex")
    assert cpu.halted and cpu.outputs == [15]


def test_example_count() -> None:
    cpu = run_example("count.hex", max_steps=1000)
    assert not cpu.halted
    # Counts 0, 3, ..., 255. Then 255 + 3 wraps to 2 (carry), and SUB gives 2 - 3 = 255,
    # so 255 is printed twice before counting down to 0.
    up = list(range(0, 256, 3))
    down = list(range(255, -1, -3))
    assert cpu.outputs[: len(up) + len(down)] == up + down
