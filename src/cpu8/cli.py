"""Command-line entry point: `cpu8 run program.hex --trace`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cpu8.emulator import CPU
from cpu8.loader import load_program


def cmd_run(args: argparse.Namespace) -> int:
    cpu = CPU.from_program(load_program(args.program))

    if args.trace:
        print(f"{'':16}{cpu.state_line()}")
    steps = 0
    while not cpu.halted and steps < args.max_steps:
        pc = cpu.pc
        instr = cpu.step()
        steps += 1
        if args.trace:
            print(f"{pc:2d}: {instr!s:<10}  {cpu.state_line()}")

    print(f"outputs: {cpu.outputs}")
    if not cpu.halted:
        print(f"did not halt within {args.max_steps} steps", file=sys.stderr)
        return 1
    print(f"halted after {steps} instructions")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cpu8", description="8-bit breadboard CPU toolchain")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run a program in the emulator")
    run.add_argument("program", type=Path, help=".bin or .hex file")
    run.add_argument("--trace", action="store_true", help="print state after every instruction")
    run.add_argument("--max-steps", type=int, default=10_000)
    run.set_defaults(func=cmd_run)

    args = parser.parse_args(argv)
    result: int = args.func(args)
    return result


if __name__ == "__main__":
    sys.exit(main())
