"""Aggregate run results into the comparison tables (SC-002, SC-004).

python -m fixforward.bench --baseline results/base-1 [results/base-2 …] --meko results/meko-1 [...]
                           [--ablation name=results/dir …] [--out results]
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

GROUPS = ("first", "repeat", "validate", "unknown")


def load_rows(run_dir: Path) -> list[dict]:
    rows = [json.loads(line) for line in (run_dir / "tickets.jsonl").read_text().splitlines() if line.strip()]
    quality = run_dir / "quality.jsonl"
    if quality.exists():
        scores = {g["ticket"]: g["score"] for g in map(json.loads, quality.read_text().splitlines()) if g}
        for r in rows:
            r["quality"] = scores.get(r["ticket"])
    return rows


def assign_groups(rows: list[dict]) -> None:
    seen: set[str] = set()
    for r in sorted(rows, key=lambda r: r["seq"]):
        if r["segment"] == "unknown":
            r["group"] = "unknown"
        elif r["segment"] == "validate":
            r["group"] = "validate"
        else:
            r["group"] = "repeat" if r["true_root_cause"] in seen else "first"
        if r["true_root_cause"]:
            seen.add(r["true_root_cause"])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def group_stats(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        return {"n": 0}
    k = sum(1 for r in rows if r["correct"])
    return {
        "n": n,
        "input_tokens": statistics.mean(r["input_tokens"] for r in rows),
        "output_tokens": statistics.mean(r["output_tokens"] for r in rows),
        "tool_calls": statistics.mean(r["tool_calls"] for r in rows),
        "llm_calls": statistics.mean(r["llm_calls"] for r in rows),
        "seconds": statistics.mean(r["seconds"] for r in rows),
        "time_to_answer": statistics.mean(r.get("time_to_answer", r["seconds"]) for r in rows),
        "accuracy": k / n,
        "accuracy_ci95": wilson(k, n),
        "reuse_rate": sum(1 for r in rows if r["reused_fix"]) / n,
        "wrong_reuse": sum(1 for r in rows if r["wrong_reuse"]),
        "quality": statistics.mean(r["quality"] for r in rows) if all(r.get("quality") for r in rows) else None,
    }


def summarize_mode(run_dirs: list[Path]) -> dict:
    per_run = []
    for d in run_dirs:
        rows = load_rows(d)
        assign_groups(rows)
        by = defaultdict(list)
        for r in rows:
            by[r["group"]].append(r)
        per_run.append({g: group_stats(by[g]) for g in GROUPS} | {"all": group_stats(rows), "_rows": rows})
    out: dict = {"runs": len(per_run)}
    for g in (*GROUPS, "all"):
        stats = [p[g] for p in per_run if p[g].get("n")]
        if not stats:
            continue
        agg = {"n": stats[0]["n"]}
        for key in ("input_tokens", "output_tokens", "tool_calls", "llm_calls", "seconds", "time_to_answer", "accuracy",
                    "reuse_rate", "wrong_reuse", "quality"):
            vals = [s[key] for s in stats if s.get(key) is not None]
            if not vals:
                continue
            agg[key] = round(statistics.mean(vals), 3)
            agg[key + "_sd"] = round(statistics.stdev(vals), 3) if len(vals) > 1 else 0.0
        k = sum(round(s["accuracy"] * s["n"]) for s in stats)
        agg["accuracy_ci95"] = wilson(k, sum(s["n"] for s in stats))
        out[g] = agg
    out["_rows"] = per_run[0]["_rows"]
    return out


def pct(a: float, b: float) -> str:
    return f"{(b - a) / a * 100:+.0f}%" if a else "n/a"


def build(baseline: list[Path], meko: list[Path], ablations: dict[str, list[Path]]) -> dict:
    base, mek = summarize_mode(baseline), summarize_mode(meko)
    rb, rm = base.get("repeat", {}), mek.get("repeat", {})
    headline = {}
    if rb and rm:
        headline = {
            "input tokens per repeat ticket": pct(rb["input_tokens"], rm["input_tokens"]),
            "model calls per repeat ticket": pct(rb["llm_calls"], rm["llm_calls"]),
            "diagnostic steps per repeat ticket": pct(rb["tool_calls"], rm["tool_calls"]),
            "time to answer per repeat ticket": pct(rb["time_to_answer"], rm["time_to_answer"]),
            "accuracy on repeats (Meko vs baseline)": f"{rm['accuracy']:.0%} vs {rb['accuracy']:.0%}",
        }
    rows_b, rows_m = base.pop("_rows"), mek.pop("_rows")
    rep_b = [r for r in rows_b if r["group"] in ("repeat", "validate")]
    rep_m = {r["ticket"]: r for r in rows_m}
    labels = [r["ticket"] for r in rep_b]
    series = {
        "labels": labels,
        "tokens": {"baseline": [r["input_tokens"] for r in rep_b], "meko": [rep_m[t]["input_tokens"] for t in labels if t in rep_m]},
        "steps": {"baseline": [r["tool_calls"] for r in rep_b], "meko": [rep_m[t]["tool_calls"] for t in labels if t in rep_m]},
    }
    abl = {}
    for name, dirs in ablations.items():
        s = summarize_mode(dirs)
        rows = s.pop("_rows")
        abl[name] = {
            "all": s.get("all"),
            "after_drift_accuracy": _acc([r for r in rows if r["after_drift"]]),
            "wrong_fixes_stored": sum(1 for r in rows if r["inject_wrong_fix"] and r["stored_fix"]),
            "wrong_reuse": sum(1 for r in rows if r["wrong_reuse"]),
        }
    return {"headline": headline, "baseline": base, "meko": mek, "series": series, "ablations": abl}


def _acc(rows: list[dict]) -> float | None:
    return round(sum(r["correct"] for r in rows) / len(rows), 3) if rows else None


def _q(s: dict) -> str:
    return f"{s['quality']:.2f}" if s.get("quality") is not None else "–"


def to_markdown(summary: dict) -> str:
    lines = ["| Group | n | Mode | Input tokens | Diagnostic steps | LLM calls | Time to answer (s) | Accuracy (95% CI) | Answer quality (1-5) | Reuse rate | Wrong reuse |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for g in (*GROUPS, "all"):
        for mode in ("baseline", "meko"):
            s = summary[mode].get(g)
            if not s:
                continue
            ci = s["accuracy_ci95"]
            lines.append(f"| {g} | {s['n']} | {mode} | {s['input_tokens']:.0f} ± {s['input_tokens_sd']:.0f} | "
                         f"{s['tool_calls']:.2f} | {s['llm_calls']:.2f} | {s['time_to_answer']:.1f} | "
                         f"{s['accuracy']:.0%} ({ci[0]:.0%}–{ci[1]:.0%}) | {_q(s)} | {s['reuse_rate']:.0%} | {s['wrong_reuse']:.1f} |")
    if summary["ablations"]:
        lines += ["", "| Variant | Accuracy | After-drift accuracy | Wrong fixes stored | Wrong reuses |", "|---|---|---|---|---|"]
        for name, a in summary["ablations"].items():
            acc = a["all"]["accuracy"] if a["all"] else 0
            lines.append(f"| {name} | {acc:.0%} | {a['after_drift_accuracy']} | {a['wrong_fixes_stored']} | {a['wrong_reuse']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", nargs="+", type=Path, required=True)
    p.add_argument("--meko", nargs="+", type=Path, required=True)
    p.add_argument("--ablation", nargs="*", default=[], help="name=dir[,dir…]")
    p.add_argument("--out", type=Path, default=Path("results"))
    a = p.parse_args()
    ablations = {}
    for spec in a.ablation:
        name, dirs = spec.split("=", 1)
        ablations[name] = [Path(d) for d in dirs.split(",")]
    summary = build(a.baseline, a.meko, ablations)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1))
    (a.out / "summary.md").write_text(to_markdown(summary))
    print(to_markdown(summary))
    print(json.dumps(summary["headline"], indent=1))


if __name__ == "__main__":
    main()
