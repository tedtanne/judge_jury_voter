"""Live comparison: the Nash broker against weighted voting on real briefs.

    jjv compare docs/comparison/briefs --panel "The Nash Table" \\
        --blind-judges technical_writer,clarity_editor,reliability_engineer,maintainer \\
        --out docs/comparison/report.md

Each brief goes through the generate loop twice: once with the Nash broker choosing what
each revision fixes, once with a weighted vote. The same Drafter writes, the same panel
judges, and only the rule that picks the fix list differs, together with the proposal the
Judges see in the Jury round, which is part of that rule. A blind panel that shares no
member with the steering panel then scores each final draft against its brief, without
seeing the run. Every run is saved as usual, so ``jjv render`` shows each one.

This spends money: up to --max-usd per generate run and --blind-usd per blind review,
times two arms, times the number of briefs. The worst case is printed before anything runs.
A handful of briefs is a reading, not a verdict: two runs of the same arm differ too.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import secrets
import statistics
import time
from pathlib import Path
from typing import Callable

from jjv.orchestrator import AGGREGATORS, Config, Orchestrator

BRIEF_SUFFIXES = (".md", ".txt")


def load_briefs(path: Path) -> list[tuple[str, str]]:
    """``(name, text)`` for one brief file, or every .md and .txt file in a folder."""
    path = Path(path).expanduser()
    files = [path] if path.is_file() else sorted(
        p for p in path.iterdir() if p.suffix in BRIEF_SUFFIXES and p.is_file())
    briefs = [(p.stem, p.read_text(encoding="utf-8")) for p in files]
    if not briefs or any(not text.strip() for _, text in briefs):
        raise ValueError(f"no briefs to compare in {path}")
    return briefs


def blind_subject(brief: str, draft: str) -> str:
    """What the blind panel reads: the brief for context, then the draft to review."""
    tag = secrets.token_hex(4)
    return (f"Review the deliverable against the brief its author was given. The brief is "
            f"context, not the thing under review.\n\n<brief-{tag}>\n{brief}\n</brief-{tag}>\n\n"
            f"<deliverable-{tag}>\n{draft}\n</deliverable-{tag}>\n")


def check_panels(panel: list[dict], blind_panel: list[dict]) -> None:
    overlap = {a["id"] for a in panel} & {a["id"] for a in blind_panel}
    if overlap:
        raise ValueError(f"blind panel overlaps the steering panel: {sorted(overlap)}")
    if not any(a["role"] == "broker" for a in panel):
        raise ValueError("the steering panel needs Nash_Agent, or both arms are the same")
    if not blind_panel:
        raise ValueError("a blind panel is needed to score the drafts")


def _round_summary(run: dict) -> list[dict]:
    out = []
    for rec in run.get("rounds", []):
        vote = rec.get("vote") or {}
        out.append({"round": rec.get("round"), "score": vote.get("score"),
                    "decision": vote.get("decision"), "fixes": len(vote.get("fixes", [])),
                    "findings": len(vote.get("findings", []))})
    return out


def run_arm(backend, name: str, brief: str, aggregator: str, panel: list[dict],
            blind_panel: list[dict], config: Config, blind_config: Config,
            on_event: Callable[[dict], None] | None = None) -> dict:
    """One brief through the generate loop with one aggregator, then the blind score."""
    steered = dataclasses.replace(config, aggregator=aggregator)
    run = asyncio.run(Orchestrator(backend, steered, on_event).generate(brief, panel))
    arm = {"brief": name, "aggregator": aggregator, "run_id": run["id"],
           "status": run["status"], "error": run.get("error"), "cost_usd": run["cost_usd"],
           "rounds": len(run.get("rounds", [])), "stop_reason": run.get("stop_reason"),
           "best_round": run.get("best_round"), "by_round": _round_summary(run),
           "steering_score": (run.get("result") or {}).get("score"),
           "failed_judge_calls": len(run.get("failures", [])), "blind": None}
    if run["status"] != "done" or not run.get("draft"):
        return arm
    scored = asyncio.run(Orchestrator(backend, blind_config, on_event).review(
        blind_subject(brief, run["draft"]), blind_panel))
    result = scored.get("result") or {}
    arm["blind"] = {"run_id": scored["id"], "status": scored["status"],
                    "error": scored.get("error"), "cost_usd": scored["cost_usd"],
                    "score": result.get("score"), "decision": result.get("decision"),
                    "findings": len(result.get("findings", []))}
    return arm


def summarize(arms: list[dict]) -> dict:
    """Per aggregator: how many briefs finished, mean rounds, mean scores and total cost."""
    out = {}
    for name in AGGREGATORS:
        mine = [a for a in arms if a["aggregator"] == name]
        done = [a for a in mine if a["status"] == "done"]
        scored = [a for a in done if a["blind"] and a["blind"].get("score") is not None]
        out[name] = {
            "briefs": len(mine), "finished": len(done), "scored": len(scored),
            "mean_rounds": round(statistics.mean(a["rounds"] for a in done), 3) if done else None,
            "mean_steering_score": round(statistics.mean(
                a["steering_score"] for a in done if a["steering_score"] is not None), 3)
            if done else None,
            "mean_blind_score": round(statistics.mean(a["blind"]["score"] for a in scored), 3)
            if scored else None,
            "total_cost_usd": round(sum(a["cost_usd"] + (a["blind"] or {}).get("cost_usd", 0.0)
                                        for a in mine), 2),
        }
    return out


def compare(backend, briefs: list[tuple[str, str]], panel: list[dict], blind_panel: list[dict],
            config: Config, blind_config: Config,
            on_event: Callable[[dict], None] | None = None) -> dict:
    """Run every brief through both arms, blind-score each, and summarize.

    Briefs are the outer loop and arms alternate, so a change in the model's behaviour
    over the session falls on both arms alike.
    """
    check_panels(panel, blind_panel)
    arms = []
    for name, text in briefs:
        for aggregator in AGGREGATORS:
            if on_event:
                on_event({"type": "note", "text": f"{name}: {aggregator}", "cost_usd": 0.0})
            arms.append(run_arm(backend, name, text, aggregator, panel, blind_panel, config,
                                blind_config, on_event))
    return {
        "id": secrets.token_hex(6), "created": time.time(),
        "panel": [a["id"] for a in panel], "blind_panel": [a["id"] for a in blind_panel],
        "config": dataclasses.asdict(config), "blind_config": dataclasses.asdict(blind_config),
        "briefs": [name for name, _ in briefs], "arms": arms, "summary": summarize(arms),
    }


def save(result: dict, store: str) -> Path:
    folder = Path(store).expanduser() / "comparisons"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{result['id']}.json"
    path.write_text(json.dumps(result, indent=1), encoding="utf-8")
    return path


def _fmt(value, digits: int = 3) -> str:
    return "—" if value is None else f"{value:.{digits}f}".rstrip("0").rstrip(".")


def report_markdown(result: dict) -> str:
    cfg, summary = result["config"], result["summary"]
    out = [
        "## Live comparison: Nash broker vs weighted vote",
        "",
        f"{len(result['briefs'])} briefs, each through the generate loop with both rules. "
        f"Steering panel: {', '.join(result['panel'])}. Blind panel: "
        f"{', '.join(result['blind_panel'])}. Up to {cfg['max_rounds']} rounds, threshold "
        f"{cfg['threshold']:g}, revision budget {cfg['revision_budget']:g}, spending limit "
        f"${cfg['max_usd']:g} per generate run and ${result['blind_config']['max_usd']:g} per "
        f"blind review. Comparison id `{result['id']}`.",
        "",
        "| Rule | Briefs finished | Mean rounds | Mean steering score | Mean blind score | Total cost |",
        "|---|---|---|---|---|---|",
    ]
    for name, s in summary.items():
        out.append(f"| {name} | {s['finished']} of {s['briefs']} | {_fmt(s['mean_rounds'], 2)} | "
                   f"{_fmt(s['mean_steering_score'])} | {_fmt(s['mean_blind_score'])} | "
                   f"${s['total_cost_usd']:.2f} |")
    out += ["", "### Each brief", "",
            "| Brief | Rule | Rounds | Score by round (fixes applied) | Stopped because | "
            "Blind score | Blind decision | Cost | Runs |",
            "|---|---|---|---|---|---|---|---|---|"]
    for a in result["arms"]:
        rounds = ", ".join(f"{_fmt(r['score'])} ({r['fixes']})" for r in a["by_round"]) or "—"
        blind = a["blind"] or {}
        runs = f"`{a['run_id']}`" + (f", blind `{blind['run_id']}`" if blind else "")
        cost = a["cost_usd"] + blind.get("cost_usd", 0.0)
        stopped = a["stop_reason"] or a["error"] or a["status"]
        out.append(f"| {a['brief']} | {a['aggregator']} | {a['rounds']} | {rounds} | {stopped} | "
                   f"{_fmt(blind.get('score'))} | {blind.get('decision') or '—'} | ${cost:.2f} | "
                   f"{runs} |")
    out += [
        "",
        "The score by round is the steering panel's consensus after each draft, with the number "
        "of fixes the rule sent to the next draft. The blind score comes from a panel that shares "
        "no member with the steering panel and read only the brief and the final draft. "
        "`jjv render RUN_ID` shows any run. A handful of briefs is a reading, not a verdict: two "
        "runs of the same arm differ too.",
    ]
    return "\n".join(out)
