"""The live comparison: both rules on each brief, blind-scored, saved and reported."""

import json

import pytest

from jjv import cli
from jjv import compare as C
from jjv.orchestrator import Config, convene
from tests.test_orchestrator import Fake, reply_for

TABLE = convene("The Nash Table")
BLIND = convene(ids=["technical_writer", "clarity_editor", "reliability_engineer", "maintainer"])


def approving(kind, aid, req):
    return reply_for(aid, score=4, rec="approve")


def test_both_arms_run_and_the_blind_panel_sees_brief_and_draft(tmp_path):
    fake = Fake(approving)
    result = C.compare(fake, [("plan", "the brief text")], TABLE, BLIND,
                       Config(store=str(tmp_path), max_rounds=2),
                       Config(jury=False, aggregator="weighted_vote", store=str(tmp_path)))
    arms = result["arms"]
    assert [a["aggregator"] for a in arms] == ["nash_broker", "weighted_vote"]
    assert all(a["status"] == "done" and a["blind"]["score"] == 4.0 for a in arms)
    assert len({a["run_id"] for a in arms} | {a["blind"]["run_id"] for a in arms}) == 4
    blind_prompts = [r.prompt for r in fake.requests if r.label.endswith("technical_writer")]
    assert blind_prompts and "the brief text" in blind_prompts[-1]
    assert "<deliverable-" in blind_prompts[-1] and "draft " in blind_prompts[-1]
    s = result["summary"]
    assert s["nash_broker"]["scored"] == 1 and s["weighted_vote"]["mean_blind_score"] == 4.0
    assert s["nash_broker"]["total_cost_usd"] > 0


def test_overlapping_or_brokerless_panels_are_refused(tmp_path):
    with pytest.raises(ValueError, match="overlaps"):
        C.check_panels(TABLE, convene(ids=["product_lead"]))
    with pytest.raises(ValueError, match="Nash_Agent"):
        C.check_panels(convene(ids=["product_lead", "staff_engineer"]), BLIND)


def test_a_failed_arm_is_recorded_without_a_blind_score(tmp_path):
    def broken(kind, aid, req):
        raise RuntimeError("no model")
    result = C.compare(Fake(broken), [("plan", "brief")], TABLE, BLIND,
                       Config(store=str(tmp_path), retries=0),
                       Config(jury=False, aggregator="weighted_vote", store=str(tmp_path)))
    assert all(a["status"] == "failed" and a["blind"] is None for a in result["arms"])
    assert result["summary"]["nash_broker"]["finished"] == 0
    assert result["summary"]["nash_broker"]["mean_blind_score"] is None
    report = C.report_markdown(result)
    assert "0 of 1" in report


def test_briefs_load_from_a_file_or_a_folder(tmp_path):
    (tmp_path / "a.md").write_text("first")
    (tmp_path / "b.txt").write_text("second")
    (tmp_path / "c.json").write_text("{}")
    assert [n for n, _ in C.load_briefs(tmp_path)] == ["a", "b"]
    assert C.load_briefs(tmp_path / "a.md") == [("a", "first")]
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError):
        C.load_briefs(tmp_path / "empty")


def test_cli_compare_writes_a_report_and_saves_the_comparison(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "ClaudeBackend", lambda: Fake(approving))
    brief = tmp_path / "plan.md"
    brief.write_text("the brief")
    store, out = tmp_path / "runs", tmp_path / "report.md"
    code = cli.main(["compare", str(brief), "--panel", "The Nash Table", "--blind-judges",
                     "technical_writer,maintainer", "--store", str(store), "--out", str(out),
                     "--max-usd", "1", "--blind-usd", "0.5"])
    assert code == 0
    report = out.read_text()
    assert "| nash_broker |" in report and "| weighted_vote |" in report and "plan" in report
    saved = list((store / "comparisons").glob("*.json"))
    assert len(saved) == 1 and json.loads(saved[0].read_text())["briefs"] == ["plan"]
    err = capsys.readouterr().err
    assert "worst case $3.00" in err


def test_cli_compare_refuses_a_blind_panel_that_overlaps(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "ClaudeBackend", lambda: Fake(approving))
    brief = tmp_path / "plan.md"
    brief.write_text("the brief")
    assert cli.main(["compare", str(brief), "--panel", "The Nash Table", "--blind-panel",
                     "Docs Crit", "--store", str(tmp_path / "runs")]) == 2
    assert "overlaps" in capsys.readouterr().err
