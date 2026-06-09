"""
Orchestrator — wires Modules 1-8 into one end-to-end run and returns a
structured result that mirrors the test case's "Expected Outcome":

    content ideas -> selected idea -> draft -> evaluation ->
    improved content -> web research -> final content -> image prompt
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import config
from src.ingest import ingest
from src.retriever import Retriever
from src.ideas import generate_ideas, select_idea
from src.generator import generate_draft
from src.evaluator import evaluate, clarify_request, Evaluation
from src.improver import improve, ImprovementResult
from src.web_research import research_web, summarize_for_article
from src.image_prompt import generate_image_prompt


@dataclass
class PipelineResult:
    request: config.ContentRequest
    clarifying_questions: List[str]
    ideas: List[Dict]
    selected_idea: Dict
    initial_draft: str
    initial_evaluation: Evaluation
    improvement: ImprovementResult
    web_notes: str
    final_content: str
    final_evaluation: Evaluation
    image_prompt: str
    meta: Dict = field(default_factory=dict)


def run(request: config.ContentRequest = config.DEFAULT_REQUEST,
        force_reingest: bool = False,
        kb_path=None) -> PipelineResult:
    # --- Module 1+2: knowledge base ---------------------------------------
    store = ingest(pdf_path=kb_path or config.KB_PDF, force=force_reingest)
    retriever = Retriever(store)

    # --- Human-in-the-loop: clarify if request is ambiguous ---------------
    questions = clarify_request(request)
    if questions:
        print("[pipeline] clarifying questions raised:")
        for q in questions:
            print(f"   - {q}")
        # In a real session we'd wait for answers; with a complete default
        # request we proceed and record that we would have asked.

    # --- Module 3: ideas ---------------------------------------------------
    ideas = generate_ideas(request, retriever)
    selected = select_idea(ideas, retriever)
    print(f"[pipeline] selected idea: {selected.get('title')}")

    # --- Module 4: draft ---------------------------------------------------
    draft = generate_draft(request, selected, retriever)
    initial_eval = evaluate(draft, request, retriever)
    print(f"[pipeline] initial draft avg score: {initial_eval.average}")

    # --- Module 6: evaluate + improve (with stopping rule) ----------------
    improvement = improve(draft, request, retriever)
    print(f"[pipeline] improvement stopped: {improvement.stopped_reason}")
    improved = improvement.final_draft

    # --- Module 7: web research (enrich) ----------------------------------
    gaps = improvement.final_eval.weaknesses
    points = research_web(request.topic, gaps,
                          language=getattr(request, "language", "English"))
    web_notes = summarize_for_article(points)

    # Final pass: regenerate grounded in KB + web notes, then re-evaluate.
    final = generate_draft(request, selected, retriever, web_notes=web_notes)
    final_eval = evaluate(final, request, retriever, revised=True)
    # Keep whichever is stronger so enrichment never lowers quality.
    if final_eval.average < improvement.final_eval.average:
        final, final_eval = improved, improvement.final_eval
    print(f"[pipeline] final avg score: {final_eval.average}")

    # --- Module 8: image prompt -------------------------------------------
    img = generate_image_prompt(final, request)

    return PipelineResult(
        request=request,
        clarifying_questions=questions,
        ideas=ideas,
        selected_idea=selected,
        initial_draft=draft,
        initial_evaluation=initial_eval,
        improvement=improvement,
        web_notes=web_notes,
        final_content=final,
        final_evaluation=final_eval,
        image_prompt=img,
        meta={"llm_provider": config.LLM_PROVIDER,
              "llm_model": config.LLM_MODEL,
              "rag_backend": store.backend,
              "chunks": len(store.chunks)},
    )
