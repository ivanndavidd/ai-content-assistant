"""
CLI entry point for the AI Content Assistant.

Examples
--------
    python main.py                      # run the default test-case scenario
    python main.py --topic "AI in software testing" \
                   --audience "QA engineers" --tone "Professional"
    python main.py --reingest           # rebuild the knowledge-base index
    python main.py --provider gemini    # use a real LLM (needs GEMINI_API_KEY)

Output is printed and also saved as a Markdown report under outputs/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from pathlib import Path

import config


def _parse_args():
    p = argparse.ArgumentParser(description="AI Content Assistant pipeline")
    p.add_argument("--topic", default=config.DEFAULT_REQUEST.topic)
    p.add_argument("--audience", default=config.DEFAULT_REQUEST.audience)
    p.add_argument("--content-type", default=config.DEFAULT_REQUEST.content_type)
    p.add_argument("--tone", default=config.DEFAULT_REQUEST.tone)
    p.add_argument("--provider", help="override LLM_PROVIDER "
                   "(mock|gemini|groq|claude|ollama)")
    p.add_argument("--kb", default=None,
                   help="path to a KB PDF (default: config.KB_PDF). "
                        "Use --list-kb to see options.")
    p.add_argument("--language", default=getattr(config.DEFAULT_REQUEST,
                   "language", "English"), help="output language")
    p.add_argument("--list-kb", action="store_true",
                   help="list available PDFs in data/ and exit")
    p.add_argument("--reingest", action="store_true",
                   help="force rebuild of the KB index")
    p.add_argument("--out", default=None, help="output markdown path")
    return p.parse_args()


def render_report(result) -> str:
    r = result
    lines = []
    A = lines.append
    A(f"# AI Content Assistant — Run Report\n")
    A(f"_Generated: {dt.datetime.now():%Y-%m-%d %H:%M}_  ")
    A(f"_Provider: `{r.meta['llm_provider']}` ({r.meta['llm_model']}) · "
      f"RAG backend: `{r.meta['rag_backend']}` · "
      f"{r.meta['chunks']} KB chunks_\n")

    A("## 1. Input")
    A(f"- **Topic:** {r.request.topic}")
    A(f"- **Audience:** {r.request.audience}")
    A(f"- **Content type:** {r.request.content_type}")
    A(f"- **Tone:** {r.request.tone}\n")

    if r.clarifying_questions:
        A("## 1b. Clarifying questions (human-in-the-loop)")
        for q in r.clarifying_questions:
            A(f"- {q}")
        A("")

    A("## 2. Content ideas")
    for i, idea in enumerate(r.ideas, 1):
        A(f"{i}. **{idea.get('title')}** — {idea.get('angle')}  "
          f"\n   _why:_ {idea.get('why','')}")
    A("")

    A("## 3. Selected idea")
    A(f"**{r.selected_idea.get('title')}** — {r.selected_idea.get('angle')}\n")

    A("## 4. Initial draft")
    A(r.initial_draft + "\n")

    A("## 5. Evaluation (initial)")
    A(_render_eval(r.initial_evaluation))

    A("## 6. Improvement loop")
    for it in r.improvement.history:
        A(f"- **Iteration {it.n}** — avg "
          f"`{it.evaluation.average}`"
          + (f" — _{it.stopped_reason}_" if it.stopped_reason else ""))
    A(f"\n**Stopping rule outcome:** {r.improvement.stopped_reason}\n")

    A("## 7. Web research (enrichment)")
    A(r.web_notes or "_No web notes._")
    A("")

    A("## 8. Final content")
    A(r.final_content + "\n")

    A("## 9. Final evaluation")
    A(_render_eval(r.final_evaluation))

    A("## 10. Image prompt")
    A(f"> {r.image_prompt}\n")

    return "\n".join(lines)


def _render_eval(ev) -> str:
    rows = ["| Criteria | Score |", "|---|---|"]
    for k, v in ev.scores.items():
        rows.append(f"| {k} | {v} |")
    rows.append(f"| **Average** | **{ev.average}** |")
    out = "\n".join(rows)
    if ev.weaknesses:
        out += "\n\n**Weaknesses:**\n" + "\n".join(f"- {w}" for w in ev.weaknesses)
    if ev.suggestions:
        out += "\n\n**Suggestions:**\n" + "\n".join(f"- {s}" for s in ev.suggestions)
    return out + "\n"


def main():
    args = _parse_args()

    if args.list_kb:
        files = config.list_kb_files()
        print("Available knowledge-base PDFs in data/:")
        for f in files:
            print(f"  - {f.name}")
        return

    if args.provider:
        provider = args.provider.lower()
        os.environ["LLM_PROVIDER"] = provider
        # config was imported before this; refresh the provider value and,
        # unless the user pinned LLM_MODEL, the provider's default model too.
        config.LLM_PROVIDER = provider
        if "LLM_MODEL" not in os.environ:
            config.LLM_MODEL = config._DEFAULT_MODELS.get(provider, config.LLM_MODEL)

    request = config.ContentRequest(
        topic=args.topic, audience=args.audience,
        content_type=args.content_type, tone=args.tone,
        language=args.language)

    kb_path = Path(args.kb) if args.kb else config.KB_PDF

    # Import after potential provider override so llm picks it up.
    from src.pipeline import run
    result = run(request, force_reingest=args.reingest, kb_path=kb_path)

    report = render_report(result)
    out_path = Path(args.out) if args.out else (
        config.OUTPUT_DIR / "sample_run.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")

    print("\n" + "=" * 70)
    print(f"Report written to: {out_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
