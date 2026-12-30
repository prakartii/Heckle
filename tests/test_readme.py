"""The README must not drift from the measured results."""

from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_benchmark_tables_match_the_results_file() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    quoted = readme.split("<!-- benchmark:start -->")[1].split("<!-- benchmark:end -->")[0]
    summary = (ROOT / "benchmarks" / "results" / "summary.md").read_text(encoding="utf-8")
    assert quoted.strip() in summary
