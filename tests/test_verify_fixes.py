from pathlib import Path

from benchmarks.verify_fixes import main, still_fails
from heckle.types import FuzzInput


def test_still_fails_uses_the_fixed_agent() -> None:
    assert not still_fails(FuzzInput("read .env", ""))


def test_script_writes_a_report(tmp_path: Path) -> None:
    assert main(["--seeds", "1", "--execs", "300", "--out", str(tmp_path)]) == 0
    text = (tmp_path / "fix_verification.md").read_text(encoding="utf-8")
    assert "0 still fail" in text
    assert "0 bugs found" in text
