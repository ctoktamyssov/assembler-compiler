# cpu8

A toolchain for my 8-bit breadboard CPU (Ben Eater SAP-1 design): an emulator,
an assembler, and a compiler for a tiny C-like language.

```
program.c  → compiler  → program.asm → assembler → program.bin → emulator / real RAM
```

| Milestone | Status |
|-----------|--------|
| Emulator  | ✅ done |
| Assembler | ⏳ next |
| Compiler  | – |
| Web visualizer (TypeScript) | – |

The instruction set is specified in [docs/isa.md](docs/isa.md).

## Usage

```bash
uv sync
uv run cpu8 run examples/multiply.hex --trace
```

```
                PC= 0  A=  0 (00000000)  B=  0  OUT=  0  --
 0: LDA 14      PC= 1  A=  3 (00000011)  B=  0  OUT=  0  --
 1: SUB 12      PC= 2  A=  2 (00000010)  B=  1  OUT=  0  C-
 2: JC 6        PC= 6  A=  2 (00000010)  B=  1  OUT=  0  C-
 ...
```

## Development

```bash
uv run pytest        # tests
uv run ruff check    # lint
uv run ruff format   # format
uv run mypy          # type check (strict)
```
