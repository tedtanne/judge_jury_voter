"""Tests for the broker-vs-voting evaluation harness. No API key needed."""

import random

from jjv import eval_broker as E


def test_panels_are_reproducible():
    assert E.make_panel(random.Random(3)) == E.make_panel(random.Random(3))


def test_both_aggregators_respect_budget_and_vetoes():
    rng = random.Random(11)
    for _ in range(25):
        panel = E.make_panel(rng)
        _, findings, forced, _ = E.NashBroker().build(panel)
        floor = sum(findings[k].cost for k in forced)
        for select in E.AGGREGATORS.values():
            chosen = select(panel, 8.0)
            assert sum(findings[k].cost for k in chosen) <= max(8.0, floor) + 1e-9
            assert E.vetoes_satisfied(panel, chosen)


def test_loud_judge_only_inflates_a_judge_without_veto():
    rng = random.Random(5)
    panel = E.make_panel(rng)
    loud = E.make_loud(panel, rng)
    changed = [i for i, (a, b) in enumerate(zip(panel, loud)) if a != b]
    assert len(changed) == 1 and not panel[changed[0]]["veto"]
    assert loud[changed[0]]["recommendation"] == "reject"


def test_metrics_are_bounded():
    r = E.run_offline(trials=20, seed=2)
    for res in r.values():
        for m in ("loud_judge_displacement", "noise_stability",
                  "veto_satisfaction", "utilitarian_efficiency"):
            assert 0.0 <= getattr(res, m) <= 1.0
        assert res.judges_shut_out >= 0


def test_broker_resists_a_loud_judge_better_than_voting():
    # The headline claim, checked on a fixed seed so CI catches regressions.
    r = E.run_offline(trials=60, seed=7)
    assert r["nash_broker"].loud_judge_displacement < r["weighted_vote"].loud_judge_displacement
    assert r["nash_broker"].judges_shut_out <= r["weighted_vote"].judges_shut_out


def test_report_and_cli(tmp_path):
    out = tmp_path / "eval.md"
    assert E.main(["--trials", "5", "--seed", "1", "--out", str(out)]) == 0
    text = out.read_text()
    assert "| Metric |" in text and "Nash broker" in text


def test_live_comparison_with_stub_runner():
    def run_fn(subject, aggregator):
        return {"rounds": 2 if aggregator == "nash_broker" else 3, "score": 4.0}
    s = E.run_live_comparison(["a", "b"], run_fn)
    assert s["nash_broker"]["mean_rounds"] == 2 and s["weighted_vote"]["subjects"] == 2


def test_weighted_vote_counts_endorsements_like_the_broker():
    a = {"archetype_id": "a", "weight": 1.0, "veto": False, "veto_dimensions": [],
         "recommendation": "revise",
         "findings": [{"id": "A-1", "title": "f", "severity": "major", "dimension": "x"}]}
    b = {"archetype_id": "b", "weight": 1.0, "veto": False, "veto_dimensions": [],
         "recommendation": "revise", "endorses": ["A-1"],
         "findings": [{"id": "B-1", "title": "g", "severity": "major", "dimension": "x"}]}
    # One major fits the budget. Without the endorsement the two tie and the first id wins
    # either way; with it, A-1 has 1.5 votes to B-1's 1 whichever order the Judges come in.
    assert E.weighted_vote_select([b, a], 2.0) == ["a-1"]
    b_no = {**b, "endorses": []}
    assert E.weighted_vote_select([b_no, a], 2.0) == ["a-1"]  # tie, lexicographic
    c = {**b, "findings": [{"id": "B-1", "title": "g", "severity": "major", "dimension": "x"}],
         "weight": 1.2, "endorses": []}
    assert E.weighted_vote_select([c, a], 2.0) == ["b-1"]
    c_endorsing = {**c, "endorses": ["A-1"]}
    assert E.weighted_vote_select([c_endorsing, a], 2.0) == ["a-1"]


def test_replay_on_saved_runs_uses_final_verdicts_and_skips_the_rest(tmp_path):
    import json
    from jjv.orchestrator import convene
    from tests.test_orchestrator import Fake, review
    panel = convene("The Nash Table")
    for i in range(2):
        run = review(Fake(cost=0.0), panel, store=str(tmp_path))
        (tmp_path / f"{run['id']}.json").write_text(json.dumps(run))
    (tmp_path / "reputation.json").write_text("{}")
    (tmp_path / "broken.json").write_text("not json")
    results, meta = E.run_records(tmp_path.glob("*.json"))
    assert meta["records"] == 2 and 0.0 <= meta["rule_agreement"] <= 1.0
    for res in results.values():
        assert 0.0 <= res.noise_stability <= 1.0
    assert E.final_verdicts({"status": "failed", "rounds": []}) is None
    out = tmp_path / "live.md"
    assert E.main(["--records", str(tmp_path), "--out", str(out)]) == 0
    assert "recorded live panels" in out.read_text() and "2 saved runs" in out.read_text()
