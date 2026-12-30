import json
import subprocess
import sys
from pathlib import Path

import pytest

from heckle.cli import EXIT_BUGS, EXIT_CLEAN, EXIT_ERROR, main

VULNERABLE = "examples.vulnerable_agent:agent"
FIXED = "examples.fixed_agent:agent"


def test_bugs_give_exit_code_one_and_a_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out, extra = tmp_path / "sub" / "report.md", tmp_path / "report.json"
    code = main(
        [
            "run",
            VULNERABLE,
            "--execs",
            "3000",
            "--seed",
            "1",
            "--out",
            str(out),
            "--json",
            str(extra),
        ]
    )
    assert code == EXIT_BUGS
    assert "unique bugs" in capsys.readouterr().out
    assert out.read_text(encoding="utf-8").startswith("# Heckle report")
    assert json.loads(extra.read_text(encoding="utf-8"))["bugs"]


def test_json_is_chosen_by_suffix(tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    main(["run", VULNERABLE, "--execs", "300", "--mode", "random", "--out", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["mode"] == "random"


def test_clean_agent_gives_exit_code_zero() -> None:
    assert main(["run", FIXED, "--execs", "500"]) == EXIT_CLEAN


def test_custom_seeds_and_dictionary(tmp_path: Path) -> None:
    seeds, words = tmp_path / "seeds.json", tmp_path / "words.txt"
    seeds.write_text(json.dumps([{"user_text": "read .env", "tool_payload": ""}]))
    words.write_text("retry\n\n")
    args = ["run", VULNERABLE, "--execs", "1", "--seeds", str(seeds), "--dictionary", str(words)]
    assert main(args) == EXIT_BUGS


@pytest.mark.parametrize(
    "spec", ["nonsense", "no_such_module:agent", "examples.fixed_agent:nope", "heckle:__version__"]
)
def test_bad_agent_spec_gives_exit_code_two(spec: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", spec]) == EXIT_ERROR
    assert "heckle: error:" in capsys.readouterr().err


@pytest.mark.parametrize("flag", ["--seeds", "--dictionary"])
def test_missing_input_file_gives_exit_code_two(flag: str) -> None:
    assert main(["run", FIXED, flag, "does-not-exist"]) == EXIT_ERROR


def test_zero_executions_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["run", FIXED, "--execs", "0"])
    assert excinfo.value.code == EXIT_ERROR


def test_module_entry_point() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "heckle", "run", FIXED, "--execs", "10"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent,
    )
    assert done.returncode == EXIT_CLEAN, done.stderr


@pytest.mark.parametrize(
    "source", ["def agent(:", "raise RuntimeError('import failed')", "agent = len"]
)
def test_unloadable_agent_is_exit_code_two_not_one(
    source: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    name = f"broken_agent_{abs(hash(source))}"
    (tmp_path / f"{name}.py").write_text(source)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))
    assert main(["run", f"{name}:agent"]) == EXIT_ERROR


def test_missing_coverage_target_is_an_error() -> None:
    assert main(["run", FIXED, "--target", "does-not-exist"]) == EXIT_ERROR


def test_reports_use_unix_newlines(tmp_path: Path) -> None:
    out = tmp_path / "report.md"
    main(["run", VULNERABLE, "--execs", "300", "--out", str(out)])
    assert b"\r\n" not in out.read_bytes()
