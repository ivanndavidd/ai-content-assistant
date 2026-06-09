"""
Module 5 — Self-evaluation (+ human-in-the-loop hook).

Scores a draft on the six criteria from the test case (1-10 each):
clarity, relevance, completeness, accuracy, actionability,
alignment_with_kb — and returns weaknesses + concrete suggestions that
the improvement loop (Module 6) acts on.

Also exposes `clarify_request`: if the user's request is ambiguous, the
assistant should ask before generating (the "clarify to user" expectation).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import config
from src.llm import get_llm
from src.retriever import Retriever

SYSTEM = ("You are a meticulous content quality reviewer. You score drafts "
          "honestly against explicit criteria and justify weaknesses. "
          "You always respond in valid JSON.")


@dataclass
class Evaluation:
    scores: Dict[str, float]
    weaknesses: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)

    @property
    def average(self) -> float:
        return round(sum(self.scores.values()) / max(1, len(self.scores)), 2)


def evaluate(draft: str, request: config.ContentRequest,
             retriever: Retriever, revised: bool = False) -> Evaluation:
    kb = retriever.context_block(request.topic, top_k=config.RAG.top_k)
    criteria = ", ".join(config.EVAL_CRITERIA)
    tag = "This is a REVISED draft. " if revised else ""
    prompt = f"""{tag}Score the article below from 1-10 on each criteria: {criteria}.

Definitions:
- clarity: easy to follow, well structured.
- relevance: fits topic, audience ({request.audience}) and tone ({request.tone}).
- completeness: covers the subject without major gaps.
- accuracy: factually correct, no unsupported claims.
- actionability: reader can act on it.
- alignment_with_kb: consistent with and grounded in the knowledge base.

Knowledge base reference:
{kb}

Article:
---
{draft}
---

Return JSON:
{{"scores": {{"clarity": n, "relevance": n, "completeness": n, "accuracy": n,
"actionability": n, "alignment_with_kb": n}},
"weaknesses": ["..."], "suggestions": ["..."]}}"""
    data = get_llm().complete_json(prompt, SYSTEM)
    raw = data.get("scores", {})
    scores = {c: float(raw.get(c, 6.0)) for c in config.EVAL_CRITERIA}
    return Evaluation(
        scores=scores,
        weaknesses=data.get("weaknesses", []),
        suggestions=data.get("suggestions", []),
    )


def clarify_request(request: config.ContentRequest) -> List[str]:
    """
    Human-in-the-loop: surface clarifying questions when the request is
    under-specified. Returns an empty list when the request is clear.
    """
    questions: List[str] = []
    if not request.topic or len(request.topic.split()) < 2:
        questions.append("What specifically should the article focus on within "
                         "this topic?")
    if not request.audience:
        questions.append("Who is the target audience?")
    if not request.tone:
        questions.append("What tone should the article take?")
    return questions
