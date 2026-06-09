"""
Module 4 — Content generator.

Turn the selected idea into a structured draft article, grounded in
knowledge-base context retrieved for the idea.
"""
from __future__ import annotations

from typing import Dict, List

import config
from src.llm import get_llm
from src.retriever import Retriever

SYSTEM = ("You are an expert technical writer. You write clear, structured, "
          "accurate articles and ground claims in the provided knowledge base, "
          "citing pages as [KB p.N] where relevant.")


def generate_draft(request: config.ContentRequest,
                   idea: Dict,
                   retriever: Retriever,
                   web_notes: str = "") -> str:
    kb = retriever.context_block(
        f"{idea.get('title','')} {idea.get('angle','')} {request.topic}",
        top_k=config.RAG.top_k)
    web_block = f"\n\nExternal research notes:\n{web_notes}" if web_notes else ""
    lang = getattr(request, "language", "English")
    prompt = f"""Write a {request.content_type.lower()} for this audience: {request.audience}.
Tone: {request.tone}.
IMPORTANT: Write the entire article in {lang}.

Selected idea:
Title: {idea.get('title')}
Angle: {idea.get('angle')}

Use these knowledge-base excerpts as the primary reference:
{kb}{web_block}

Requirements:
- Use clear Markdown headings (Introduction, body sections, Conclusion).
- Be practical and actionable for the audience.
- Ground key claims in the knowledge base; cite as [KB p.N].
- Keep it focused (roughly 500-800 words)."""
    return get_llm().complete(prompt, SYSTEM)


def revise_draft(draft: str,
                 weaknesses: List[str],
                 suggestions: List[str],
                 retriever: Retriever,
                 request: config.ContentRequest) -> str:
    kb = retriever.context_block(request.topic, top_k=config.RAG.top_k)
    lang = getattr(request, "language", "English")
    prompt = f"""Improve and revise the article below. Write in {lang}.

Identified weaknesses:
{_bullets(weaknesses)}

Suggestions to apply:
{_bullets(suggestions)}

Knowledge base for grounding:
{kb}

Current article:
---
{draft}
---

Return the improved article in full (Markdown). Keep what works; fix the
weaknesses; strengthen knowledge-base grounding and actionability."""
    return get_llm().complete(prompt, SYSTEM)


def _bullets(items: List[str]) -> str:
    return "\n".join(f"- {x}" for x in items) if items else "- (none)"
