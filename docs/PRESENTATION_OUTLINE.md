# Presentation Outline (PPT breakdown)

Suggested ~10-slide deck for the submission / D-day presentation.

---

### Slide 1 — Title
- **AI Content Assistant** — Knowledge Base · Self-Evaluation · Web Research
- Your name · date · "Recruitment Test Case — AI Engineer"

### Slide 2 — The problem
- Turn a *topic* into a *high-quality article*, grounded in an internal KB.
- 7 required capabilities: ideas → KB(RAG) → draft → self-eval → improve →
  web research → image prompt.
- Test scenario: *AI in software testing* for QA/DevOps/managers.

### Slide 3 — Architecture (one diagram)
- Use the diagram from `docs/DESIGN.md` §2.
- Highlight 3 pillars: **RAG knowledge base**, **pluggable LLM**, **eval+improve loop**.

### Slide 4 — Knowledge base / RAG
- PDF → **chunk (800/150 overlap)** → embed (MiniLM) → **FAISS** index.
- 143 pages → **497 chunks**; each chunk cites its source page `[KB p.N]`.
- Resilient: **TF-IDF fallback** if embeddings unavailable.

### Slide 5 — Content generation
- 3 ideas → KB-grounded **selection heuristic** → structured draft.
- Show the generated ideas + selected idea from `outputs/sample_run.md`.

### Slide 6 — Self-evaluation
- Scored 1–10 on **6 criteria** (clarity, relevance, completeness, accuracy,
  actionability, **alignment-with-KB**).
- Human-in-the-loop: assistant asks **clarifying questions** when input is vague.
- Show the evaluation table (initial avg vs final avg).

### Slide 7 — Improvement loop + stopping rule
- evaluate → revise → re-evaluate.
- **Stopping rule:** avg ≥ 8.0 **or** 3 iterations **or** gain < 0.3.
- Why it matters: guarantees termination (no endless loops).

### Slide 8 — Web research (responsible use)
- *Working integration optional* → stub + mock now, Firecrawl-ready.
- **Selected** (research the evaluator's gaps) → **Summarised** (atomic sourced
  points) → **Responsible** (cite, cross-check KB, no verbatim copy).

### Slide 9 — Image prompt + final output
- One text-to-image prompt representing the article.
- Show final article excerpt + image prompt.

### Slide 10 — Trade-offs & demo
- Key trade-offs table (local vs API, mock vs real LLM, stub web research).
- Live: `python main.py` → `outputs/sample_run.md`, or `streamlit run app.py`.
- What I'd add with more time: API embeddings, semantic chunking, live Firecrawl.

---

**Demo script (90 seconds):**
1. `streamlit run app.py` → pick a document in the dropdown → fields auto-fill
   to match it → **Run pipeline**.
2. English scenario (`software-testing-guide-book.pdf`): show the **improvement
   loop working** — draft avg **7.83 → 9.67** after one revision.
3. Switch the dropdown to `kebijakan-moneter-rupiah-bi.pdf` → same pipeline now
   produces a **Bahasa Indonesia** economics article (avg 8.83) → proves the KB
   is swappable and the system is multilingual.
4. Open the saved reports in `outputs/` to walk slides 5–9 against real output.

**Two ready-made sample outputs to reference:**
- `outputs/sample_run_EN_software_testing.md` (English — required scenario)
- `outputs/sample_run_ID_ekonomi.md` (Bahasa Indonesia — bonus, multi-doc)
