"""
KB profiling — auto-suggest sensible Topic / Audience / Tone / Language
for a chosen knowledge-base document.

When the user picks a different PDF in the UI, we read a sample of its
text and ask the LLM to infer a fitting content request, so the user
does not have to hand-edit every field. The suggestion is just a
starting point — fully editable in the UI.

Results are cached per-document so we don't re-call the LLM every rerun.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import config


@dataclass
class KBProfile:
    topic: str
    audience: str
    content_type: str
    tone: str
    language: str


def _sample_text(pdf_path: Path, max_chars: int = 4000) -> str:
    """Sample real body text, skipping front matter (cover, TOC, author list)
    which often confuses language/topic detection."""
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    n = len(reader.pages)
    # Skip the first ~10% (front matter); read from the body inward.
    start = min(max(2, n // 10), max(0, n - 4))
    out = []
    for page in reader.pages[start:start + 8]:
        out.append(page.extract_text() or "")
        if sum(len(x) for x in out) > max_chars:
            break
    text = " ".join(" ".join(out).split())
    text = text.replace("�", "")          # drop PDF replacement chars
    return text[:max_chars]


def suggest_profile(pdf_path: Path) -> KBProfile:
    """Infer a content request from the document; cached to .index/<doc>/profile.json."""
    pdf_path = Path(pdf_path)
    cache = config.index_dir_for(pdf_path) / "profile.json"
    if cache.exists():
        try:
            return KBProfile(**json.loads(cache.read_text(encoding="utf-8")))
        except Exception:
            pass

    sample = _sample_text(pdf_path)
    from src.llm import get_llm
    data = get_llm().complete_json(
        f"""Based on this document excerpt, suggest a content brief for an
article that would use it as a knowledge base.

First, carefully detect the document's DOMINANT natural language by reading
the actual words (ignore any garbled characters like '�' from PDF
extraction). Common cases: English or Bahasa Indonesia. Then write the
suggested topic, audience, content_type and tone IN THAT SAME LANGUAGE.

Document excerpt:
{sample}

Return JSON (set "language" to the detected language name):
{{"topic": "...", "audience": "...", "content_type": "...",
"tone": "...", "language": "..."}}""")

    profile = KBProfile(
        topic=data.get("topic") or pdf_path.stem.replace("-", " "),
        audience=data.get("audience") or "pembaca umum",
        content_type=data.get("content_type") or "Artikel",
        tone=data.get("tone") or "Profesional dan mudah dipahami",
        language=data.get("language") or "Bahasa Indonesia",
    )

    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(profile.__dict__, ensure_ascii=False),
                         encoding="utf-8")
    except Exception:
        pass
    return profile
