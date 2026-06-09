# Design Document — AI Content Assistant

> A prototype AI assistant that turns a topic into a high-quality article using
> an internal knowledge base (RAG), self-evaluation, an improvement loop with a
> stopping rule, web-research enrichment, and an image prompt.

---

## 1. Problem & objective

Build an assistant that, from a topic, can: generate ideas → use a knowledge
base as reference → create structured content → evaluate its own output →
improve it when weak → enrich with web research → produce an image prompt.

**Test scenario:** Topic *"AI in software testing"*, audience *QA / DevOps /
engineering managers*, an *Article* in a *professional & practical* tone, using
`software-testing-guide-book.pdf` as the knowledge base.

Scope is a **prototype** — no production app, UI, auth, multi-user, deployment,
or monitoring (per the test case's scope boundary).

---

## 2. Architecture overview

```
                         ┌─────────────────────────────────────────────┐
        topic, audience  │                 ORCHESTRATOR                 │
        tone ───────────►│                (src/pipeline.py)            │
                         └───┬───────────────────────────────────┬─────┘
                             │                                   │
   ┌─────────────────────────▼───────┐               ┌───────────▼──────────┐
   │  KNOWLEDGE BASE (RAG)            │               │  LLM LAYER (pluggable)│
   │  ingest.py  → chunk → embed →    │               │  llm.py               │
   │              FAISS index         │               │  mock | gemini | groq │
   │  retriever.py → top-k chunks     │               │  claude | ollama      │
   └─────────────────────────────────┘               └──────────────────────┘
                             │
   topic ─► [3] ideas ─► select ─► [4] draft ─► [5] evaluate ─┐
                                                              │  (avg < threshold?)
                                                              ▼
                              [6] improve loop ◄── revise ◄── yes
                              (stopping rule)  ──── no ──────► [7] web research
                                                              │   (enrich)
                                                              ▼
                                            re-generate ─► final ─► [8] image prompt
```

Each numbered stage is one module under `src/`. The orchestrator runs them in
order and returns a structured `PipelineResult`.

---

## 3. Module-by-module design

### Module 1 — Ingestion (`src/ingest.py`)
**Flow:** PDF → extract text per page → **split into overlapping chunks** →
embed → store in FAISS.

- **Chunking:** 800 chars with 150-char overlap. Overlap prevents an idea from
  being cut in half at a boundary. Each chunk stores its **source page** so the
  rest of the pipeline can cite the KB as `[KB p.N]`.
- **Embeddings:** local `all-MiniLM-L6-v2` (sentence-transformers) — runs
  offline, no API cost.
- **Vector store:** FAISS `IndexFlatIP` over normalised vectors = cosine
  similarity. Index is persisted to `.index/` and cached between runs.
- **Resilience:** if the embedding stack is unavailable, it transparently falls
  back to a **TF-IDF** index so the prototype runs on any machine.

> 143 pages → **497 chunks** in this build.

### Module 2 — Retriever (`src/retriever.py`)
Given a query, returns the top-k (default 5) most relevant chunks and formats a
citation-tagged context block for prompts. Backend-agnostic (FAISS or TF-IDF).

### Module 3 — Idea generation (`src/ideas.py`)
Generates 3 distinct ideas grounded in retrieved KB context, then **selects**
the idea best supported by the KB (sum of retrieval scores) — a transparent,
explainable selection heuristic.

### Module 4 — Content generation (`src/generator.py`)
Turns the selected idea into a structured Markdown draft, grounded in KB context
(and, on the final pass, web-research notes). Also provides `revise_draft()`
used by the improvement loop.

### Module 5 — Self-evaluation (`src/evaluator.py`)
Scores the draft **1–10 on six criteria**: clarity, relevance, completeness,
accuracy, actionability, **alignment with KB** — and returns concrete
*weaknesses* + *suggestions*. Also includes `clarify_request()` for the
**human-in-the-loop** expectation: if the request is ambiguous, the assistant
surfaces clarifying questions before generating.

### Module 6 — Improvement loop (`src/improver.py`)
`evaluate → revise → re-evaluate`, repeating until the **stopping rule** fires.

> **Stopping rule (guarantees termination):**
> 1. average score ≥ **8.0** (good enough), **or**
> 2. iterations ≥ **3** (hard cap), **or**
> 3. score gain < **0.3** (diminishing returns).

This directly answers the test case's "define your own stopping rule to avoid
endless improvement loops."

### Module 7 — Web research (`src/web_research.py`)
A *working integration is optional* per the test case, so this ships as a
**documented stub with a deterministic mock** plus a real Firecrawl path that
activates when `FIRECRAWL_API_KEY` is set.

**Responsible-use strategy (the graded part):**
- **Selected** — query is built from the topic **+ the evaluator's detected
  gaps**, so we research exactly what's missing; keep only reputable, on-topic
  sources; cap the number of pages.
- **Summarised** — each page is LLM-condensed into a few **atomic, sourced**
  points (no raw text dumped into the article).
- **Responsibly used** — every point keeps its **source URL** for citation;
  facts are cross-checked against the KB; nothing is copied verbatim;
  low-confidence claims are flagged, not asserted.

### Module 8 — Image prompt (`src/image_prompt.py`)
Generates one text-to-image prompt representing the final article (style,
composition, palette, aspect ratio; no text in image). Rendering is optional.

### LLM layer (`src/llm.py`)
One `complete()` / `complete_json()` interface; provider chosen by config.
**Default `mock`** = deterministic, offline, free, so anyone can run the full
architecture without an API key. Swapping to Gemini/Groq/Claude/Ollama is a
config/env change — no pipeline code changes.

---

## 4. Key trade-offs

| Decision | Chosen | Why | Trade-off |
|---|---|---|---|
| Embeddings | Local MiniLM + FAISS | Free, offline, good enough for one PDF | Lower ceiling than API embeddings |
| Fallback | TF-IDF when ST/FAISS absent | Always runnable | Keyword-level, less semantic |
| LLM default | Mock | Reviewer runs it for free | Mock text is templated, not "smart" |
| Chunking | Fixed-size + overlap | Simple, predictable | Less precise than semantic/section splitting |
| Idea selection | KB-score heuristic | Transparent, no extra LLM call | Doesn't judge audience fit |
| Stopping rule | 3-condition | Guaranteed termination | May stop before "perfect" |
| Web research | Stub + mock | Matches "optional" scope; no flaky API in demo | Not live data unless key set |
| Final-pass safety | Keep stronger of improved vs enriched | Enrichment never lowers quality | One extra generate+eval call |

---

## 5. How the test-case "Expected Outcome" maps to output

The CLI report (`outputs/sample_run.md`) contains exactly the requested
artifacts: **content ideas → selected idea → draft → evaluation → improvement
loop → web-research notes → final content → image prompt**.

---

## 6. Possible extensions (out of scope for a 7-day prototype)
- API embeddings + a managed vector DB (Chroma/pgvector) for larger corpora.
- Semantic/section-aware chunking with heading metadata.
- Real Firecrawl integration with source ranking + dedup.
- Caching of LLM calls; per-criterion weighting in evaluation.
- Multi-document knowledge bases.
