"""Load programs from disk.

Two formats:
  .bin  raw bytes (what the assembler will produce)
  .hex  text, whitespace-separated hex bytes, `#` starts a comment. Handy for
        hand-assembled programs before the assembler exists. A line of the form
        `@N` moves the write position to address N (decimal).
"""

from __future__ import annotations

from pathlib import Path

from cpu8.isa import RAM_SIZE


def parse_hex(text: str) -> list[int]:
    ram = [0] * RAM_SIZE
    addr = 0
    used = 0
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("@"):
            addr = int(line[1:])
            continue
        for token in line.split():
            if addr >= RAM_SIZE:
                raise ValueError(f"line {lineno}: address {addr} is past end of RAM")
            value = int(token, 16)
            if not 0 <= value <= 0xFF:
                raise ValueError(f"line {lineno}: {token!r} is not a byte")
            ram[addr] = value
            addr += 1
            used = max(used, addr)
    return ram[:used]


def load_program(path: Path) -> list[int]:
    if path.suffix == ".hex":
        return parse_hex(path.read_text())
    return list(path.read_bytes())
