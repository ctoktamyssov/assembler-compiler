from pathlib import Path

import pytest

from cpu8.cli import main

EXAMPLES = Path(__file__).parent.parent / "examples"


def test_run_prints_outputs(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", str(EXAMPLES / "add.hex")]) == 0
    assert "outputs: [42]" in capsys.readouterr().out


def test_trace(capsys: pytest.CaptureFixture[str]) -> None:
    main(["run", str(EXAMPLES / "add.hex"), "--trace"])
    out = capsys.readouterr().out
    assert " 1: ADD 15" in out


def test_non_halting_program_returns_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", str(EXAMPLES / "count.hex"), "--max-steps", "20"]) == 1
    assert "did not halt" in capsys.readouterr().err


def test_bin_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prog = tmp_path / "p.bin"
    prog.write_bytes(bytes([0x1E, 0x2F, 0xE0, 0xF0] + [0] * 10 + [1, 2]))
    assert main(["run", str(prog)]) == 0
    assert "outputs: [3]" in capsys.readouterr().out
