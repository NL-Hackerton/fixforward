"""Blend Meko relevance with fix outcomes stored in Postgres (FR-012)."""

from __future__ import annotations

from dataclasses import dataclass

from .domain import Fix


@dataclass
class Candidate:
    fix: Fix
    relevance: float
    source: str
    text: str
    weight: float = 0.0


def rerank(hits: list[Candidate], *, use_outcomes: bool = True) -> list[Candidate]:
    """Order remembered fixes by relevance × smoothed success rate.

    With outcomes on, superseded fixes get weight 0 and are dropped. With outcomes off,
    the order is Meko relevance alone (the ablation baseline). Duplicate hits of the same
    fix (memory and promoted-knowledge copies) keep the best one.
    """
    best: dict[str, Candidate] = {}
    for hit in hits:
        if use_outcomes:
            hit.weight = 0.0 if hit.fix.status == "superseded" else hit.relevance * hit.fix.success_rate
        else:
            hit.weight = hit.relevance
        prev = best.get(hit.fix.id)
        if prev is None or hit.weight > prev.weight:
            best[hit.fix.id] = hit
    ranked = sorted(best.values(), key=lambda h: h.weight, reverse=True)
    return [h for h in ranked if h.weight > 0]
