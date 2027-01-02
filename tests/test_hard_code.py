"""Code that is made to stop the analyzers. The lab goes on."""

import time

import pytest

from review_lab.findings import FindingCollector


class TestHardCode:
    @pytest.mark.parametrize(
        "code",
        [
            "x = " + "(" * 5_000 + ")" * 5_000,
            "x = " + "-" * 60_000 + "1",
            "x = " + "a." * 60_000 + "b",
            "x = [" + "[" * 190 + "]" * 190 + "]",
            "a = 1\x00",
            "\ud800",
        ],
    )
    def test_the_syntax_check(self, code: str) -> None:
        started = time.perf_counter()
        try:
            FindingCollector().performance(code)
        except (RecursionError, MemoryError, ValueError):
            pass  # ``collect`` makes a note of these three.
        assert time.perf_counter() - started < 10

    def test_every_step_has_a_result(self) -> None:
        findings, steps = FindingCollector().collect("x = " + "-" * 60_000 + "1")
        assert [step.agent for step in steps] == ["security", "style", "performance"]
        assert isinstance(findings, list)

    def test_a_tool_stops_at_its_limits(self, monkeypatch) -> None:
        collector = FindingCollector()
        big = ["python3", "-c", "x = bytearray(3_000_000_000); print(len(x))"]
        assert collector._run(big, "") == ""

    def test_a_tool_sees_no_key_and_does_not_run_the_code(
        self, monkeypatch, tmp_path
    ) -> None:
        monkeypatch.setenv("GITHUB_TOKEN", "made-up-token")
        collector = FindingCollector()
        shown = collector._run(
            ["python3", "-c", "import os; print(dict(os.environ))"], ""
        )
        assert "made-up-token" not in shown
        mark = tmp_path / "ran"
        collector.collect(f"open({str(mark)!r}, 'w').close()\n")
        assert not mark.exists()
