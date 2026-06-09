"""
Module 3 — Idea generator.

From the content request (topic, audience, tone) plus knowledge-base
context, propose several distinct article ideas and select one.

Selection rule: pick the idea whose angle is most grounded in the KB
(simple, transparent heuristic) — overridable by the caller.
"""
from __future__ import annotations

from typing import List, Dict

import config
from src.llm import get_llm
from src.retriever import Retriever

SYSTEM = ("You are a senior content strategist. You propose sharp, "
          "non-overlapping article ideas grounded in the provided knowledge base.")


def generate_ideas(request: config.ContentRequest,
                   retriever: Retriever) -> List[Dict]:
    kb = retriever.context_block(request.topic, top_k=config.RAG.top_k)
    lang = getattr(request, "language", "English")
    prompt = f"""Topic: {request.topic}
Audience: {request.audience}
Content type: {request.content_type}
Tone: {request.tone}
Write the ideas (title, angle, why) in {lang}.

Knowledge base excerpts:
{kb}

Propose 3 distinct article ideas. Return ideas as JSON:
{{"ideas": [{{"title": "...", "angle": "...", "why": "..."}}]}}"""
    data = get_llm().complete_json(prompt, SYSTEM)
    ideas = data.get("ideas", [])
    if not ideas:  # robustness if a real model returns prose
        ideas = [{"title": f"{request.topic}: A Practical Guide",
                  "angle": "Broad practical overview.", "why": "Safe default."}]
    return ideas


def select_idea(ideas: List[Dict], retriever: Retriever) -> Dict:
    """Pick the idea best supported by the knowledge base."""
    best, best_score = ideas[0], -1.0
    for idea in ideas:
        query = f"{idea.get('title','')} {idea.get('angle','')}"
        hits = retriever.retrieve(query, top_k=3)
        score = sum(h.score for h in hits)
        if score > best_score:
            best, best_score = idea, score
    return best
