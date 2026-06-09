"""
Module 6 — Improvement loop with an explicit stopping rule.

Repeatedly evaluate -> revise until ANY stopping condition is met:

  1. average score >= LOOP.pass_threshold        (good enough)
  2. iterations    >= LOOP.max_iterations         (hard cap)
  3. score gain    <  LOOP.min_gain               (diminishing returns)

This guarantees termination and avoids endless improvement loops, which
the test case explicitly asks the candidate to handle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import config
from src.evaluator import evaluate, Evaluation
from src.generator import revise_draft
from src.retriever import Retriever


@dataclass
class Iteration:
    n: int
    draft: str
    evaluation: Evaluation
    stopped_reason: str = ""


@dataclass
class ImprovementResult:
    final_draft: str
    history: List[Iteration] = field(default_factory=list)
    stopped_reason: str = ""

    @property
    def final_eval(self) -> Evaluation:
        return self.history[-1].evaluation


def improve(draft: str, request: config.ContentRequest,
            retriever: Retriever) -> ImprovementResult:
    cfg = config.LOOP
    history: List[Iteration] = []

    current = draft
    ev = evaluate(current, request, retriever, revised=False)
    history.append(Iteration(0, current, ev))

    # Stop immediately if the first draft already passes.
    if ev.average >= cfg.pass_threshold:
        history[-1].stopped_reason = (
            f"passed on first draft (avg {ev.average} >= {cfg.pass_threshold})")
        return ImprovementResult(current, history, history[-1].stopped_reason)

    prev_avg = ev.average
    for i in range(1, cfg.max_iterations + 1):
        current = revise_draft(current, ev.weaknesses, ev.suggestions,
                               retriever, request)
        ev = evaluate(current, request, retriever, revised=True)
        history.append(Iteration(i, current, ev))

        gain = round(ev.average - prev_avg, 2)

        if ev.average >= cfg.pass_threshold:
            reason = f"reached quality threshold (avg {ev.average} >= {cfg.pass_threshold})"
            history[-1].stopped_reason = reason
            return ImprovementResult(current, history, reason)

        if gain < cfg.min_gain:
            reason = (f"diminishing returns (gain {gain} < {cfg.min_gain}); "
                      f"stopping to avoid an endless loop")
            history[-1].stopped_reason = reason
            return ImprovementResult(current, history, reason)

        prev_avg = ev.average

    reason = f"reached max iterations ({cfg.max_iterations})"
    history[-1].stopped_reason = reason
    return ImprovementResult(current, history, reason)
