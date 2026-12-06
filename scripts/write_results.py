"""Assemble docs/results.md from the benchmark outputs in results/.

python scripts/write_results.py --baseline results/baseline-1 results/baseline-2 --meko results/meko-1 results/meko-2 \
    --ablation "no shared fix memory=results/abl-no-memory" ... --replay results/replay/baseline-1.json results/replay/meko-1.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fixforward.bench import assign_groups, build, load_rows, to_markdown, wilson  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

METHOD = (ROOT / "docs" / "results-method.md").read_text() if (ROOT / "docs" / "results-method.md").exists() else ""


def ablation_rows(name: str, run: Path) -> dict:
    rows = [r for r in load_rows(run) if r["segment"] == "learn"]
    assign_groups(rows)
    n = len(rows)
    k = sum(r["correct"] for r in rows)
    rep = [r for r in rows if r["group"] == "repeat"]
    m = max(1, len(rep))
    return {
        "name": name, "n": n, "accuracy": k / n, "ci": wilson(k, n),
        "tokens": sum(r["input_tokens"] for r in rows) / n,
        "repeat_tokens": sum(r["input_tokens"] for r in rep) / m,
        "repeat_calls": sum(r["llm_calls"] for r in rep) / m,
        "repeat_tta": sum(r["time_to_answer"] for r in rep) / m,
        "reuse": sum(1 for r in rows if r["reused_fix"]) / n,
        "wrong_stored": sum(1 for r in rows if r["inject_wrong_fix"] and r["stored_fix"]),
        "wrong_reuse": sum(1 for r in rows if r["wrong_reuse"]),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", nargs="+", type=Path, required=True)
    ap.add_argument("--meko", nargs="+", type=Path, required=True)
    ap.add_argument("--ablation", nargs="*", default=[])
    ap.add_argument("--replay", nargs="*", type=Path, default=[])
    ap.add_argument("--gaps", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "results.md")
    a = ap.parse_args()

    summary = build(a.baseline, a.meko, {})
    (ROOT / "results" / "summary.json").write_text(json.dumps(summary, indent=1))
    parts = ["# FixForward results", "", METHOD.strip(), "", "## Main comparison", "",
             f"Runs: {len(a.baseline)} baseline and {len(a.meko)} FixForward + Meko runs over the same 80 tickets "
             "(mean ± standard deviation across runs; accuracy intervals pool the runs).", "",
             to_markdown(summary).strip(), "", "<p>Table 1. Baseline vs FixForward + Meko by ticket group</p>", ""]
    if summary["headline"]:
        parts += ["Headline (repeat tickets):", ""] + [f"- {k}: **{v}**" for k, v in summary["headline"].items()] + [""]

    if a.ablation:
        parts += ["## Ablations (learn segment: the first 48 tickets of each run)", "",
                  "| Variant | n | Accuracy (95% CI) | Input tokens / ticket | Repeat tickets: input tokens | Repeat tickets: LLM calls | Repeat tickets: time to answer (s) | Reuse rate | Wrong fixes stored | Wrong reuses |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for spec in a.ablation:
            name, path = spec.split("=", 1)
            r = ablation_rows(name, Path(path))
            parts.append(f"| {name} | {r['n']} | {r['accuracy']:.0%} ({r['ci'][0]:.0%}–{r['ci'][1]:.0%}) | {r['tokens']:.0f} | "
                         f"{r['repeat_tokens']:.0f} | {r['repeat_calls']:.2f} | {r['repeat_tta']:.1f} | {r['reuse']:.0%} | "
                         f"{r['wrong_stored']} | {r['wrong_reuse']} |")
        parts += ["", "<p>Table 2. Ablations</p>", ""]

    if a.replay:
        parts += ["## Real-world replay: public GitHub duplicate issues", "",
                  "40 pairs from astral-sh/uv and astral-sh/ruff: an issue later closed as a duplicate and the issue it duplicates. "
                  "The original issue and its maintainer answer are remembered as an approved fix; the agent must name the original "
                  "when the duplicate arrives. Baseline: all 40 known issues in the prompt. Meko: `context_search` over shared memory, top 5 results.", "",
                  "| Mode | n | Accuracy | Input tokens / issue | Top-1 retrieval | Top-3 retrieval |", "|---|---|---|---|---|---|"]
        for path in a.replay:
            s = json.loads(path.read_text())["summary"]
            for mode, v in s.items():
                h1 = f"{v['hit@1']:.0%}" if "hit@1" in v else "–"
                h3 = f"{v['hit@3']:.0%}" if "hit@3" in v else "–"
                parts.append(f"| {mode} | {v['n']} | {v['accuracy']:.0%} | {v['input_tokens']:.0f} | {h1} | {h3} |")
        parts += ["", "<p>Table 3. Real-world replay</p>", ""]

    if a.gaps and a.gaps.exists():
        gaps = json.loads(a.gaps.read_text())
        parts += ["## Self-learning loop", "", "| Weak search (from Meko self-learning) | Article | Decision | `selflearning_verify` |",
                  "|---|---|---|---|"]
        for g in gaps:
            q = g["query"].replace("\n", " ")[:90]
            parts.append(f"| {q}… | {g.get('title', '–')} | {g['decision']} | {g.get('verify') or '–'} |")
        parts += ["", "<p>Table 4. Knowledge gaps closed</p>", ""]

    notes = ROOT / "docs" / "results-notes.md"
    if notes.exists():
        parts += [notes.read_text().strip(), ""]
    a.out.write_text("\n".join(parts).rstrip() + "\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
