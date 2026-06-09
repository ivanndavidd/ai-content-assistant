# AI Content Assistant

A prototype AI assistant that turns a **topic** into a **high-quality article**
using an internal **knowledge base (RAG)**, **self-evaluation**, an
**improvement loop with a stopping rule**, **web-research enrichment**, and an
**image prompt**.

Built for the *"AI Content Assistant with Knowledge Base, Self-Evaluation, and
Web Research"* test case.

> **Runs offline, free, with no API key** (default `mock` LLM + local RAG).
> Plug in Gemini / Groq / Claude / Ollama for real LLM output via one env var.

---

## What it does (pipeline)

```
topic → 1. ideas → select → 2. draft → 3. self-evaluate (6 criteria)
      → 4. improve loop (stopping rule) → 5. web research → final → 6. image prompt
```

Mapped to the modules in `src/`:

| Stage | Module | Test-case requirement |
|---|---|---|
| Knowledge base (chunk + embed + index) | `ingest.py` | (a) Knowledge base usage / RAG |
| Retrieval | `retriever.py` | (a) RAG |
| Idea generation + selection | `ideas.py` | (b) Content generation |
| Draft / revise | `generator.py` | (b) Content generation |
| Self-evaluation + clarify | `evaluator.py` | (c) Human + self-evaluation |
| Improvement loop + stopping rule | `improver.py` | (d) Improvement flow |
| Web research (stub + strategy) | `web_research.py` | (e) Web research |
| Image prompt | `image_prompt.py` | (f) Image prompt |
| Orchestrator | `pipeline.py` | full flow |

See [`docs/DESIGN.md`](docs/DESIGN.md) for architecture & trade-offs.

---

## Quick start

### Option A — run it the way it was tested (isolated venv)
```powershell
# from the ai-content-assistant/ folder
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install "numpy<2" pypdf scikit-learn faiss-cpu sentence-transformers
.\.venv\Scripts\python.exe main.py --reingest
```
> `numpy<2` is pinned only to keep `faiss`/`sentence-transformers` happy in a
> clean environment. If you skip `faiss`/`sentence-transformers`, the app still
> runs using a built-in **TF-IDF** fallback.

### Option B — minimal (no embeddings, TF-IDF fallback)
```powershell
pip install pypdf scikit-learn
python main.py --reingest
```

The run prints progress and writes a full report under `outputs/`.

---

## Sample outputs (two scenarios)

Two full end-to-end runs are included to show the assistant works across
**different documents and languages** from the same pipeline:

| Scenario | Knowledge base | Language | Report |
|---|---|---|---|
| **AI in software testing** (the original test-case scenario) | `software-testing-guide-book.pdf` | English | [`outputs/sample_run_EN_software_testing.md`](outputs/sample_run_EN_software_testing.md) |
| **Dolar vs Rupiah & makroekonomi** (bonus: multi-document + multilingual) | `kebijakan-moneter-rupiah-bi.pdf` | Bahasa Indonesia | [`outputs/sample_run_ID_ekonomi.md`](outputs/sample_run_ID_ekonomi.md) |

Both were generated with a real LLM (Google Gemini). The English run also
demonstrates the **improvement loop in action** (draft 7.83 → 9.67 after one
revision); the pipeline, RAG, evaluation and stopping rule are identical
across both.

> The second scenario is a bonus showing the KB is swappable (dropdown in the
> UI / `--kb` on the CLI) and the output language is configurable — the
> required submission scenario is the English one.

---

## Usage

```powershell
# list the documents available as knowledge bases
python main.py --list-kb

# Scenario A — the test-case scenario (English, AI in software testing)
python main.py --kb "data/software-testing-guide-book.pdf" `
  --topic "AI in software testing" --language "English"

# Scenario B — bonus (Bahasa Indonesia, economy)
python main.py --kb "data/kebijakan-moneter-rupiah-bi.pdf" `
  --topic "Dolar vs Rupiah dan dampaknya bagi makroekonomi Indonesia" `
  --language "Bahasa Indonesia"

# rebuild the index (only after you change the PDF file contents)
python main.py --reingest
```

### LLM configuration via `.env` (no keys on the command line)
Copy `.env.example` to `.env` and fill in a key. The app loads it
automatically, so you just run `python main.py` / `streamlit run app.py`.

```ini
LLM_PROVIDER=gemini            # mock | gemini | groq | claude | ollama
LLM_MODEL=gemini-3.1-flash-lite
GEMINI_API_KEY=your-key-here   # free at https://aistudio.google.com/app/apikey
```
Leave `LLM_PROVIDER=mock` (or omit the key) to run fully offline for free.

### Optional visual demo (Streamlit)
```powershell
pip install streamlit
streamlit run app.py
```

---

## LLM providers

| provider | cost | needs |
|---|---|---|
| `mock` (default) | free | nothing — deterministic offline output |
| `gemini` | free tier | `GEMINI_API_KEY` |
| `groq` | free tier | `GROQ_API_KEY` |
| `claude` | paid | `ANTHROPIC_API_KEY` |
| `ollama` | free/local | a running Ollama server |

The provider is the **only** thing that changes between "demo offline" and "real
article generation" — all pipeline logic is identical.

---

## Configuration

All knobs live in [`config.py`](config.py):
chunk size/overlap, retrieval `top_k`, embedding model, the six evaluation
criteria, and the improvement **stopping rule** (`pass_threshold=8.0`,
`max_iterations=3`, `min_gain=0.3`).

---

## Web research note

Per the test case, a *working* web integration is **optional**. Module 7 ships a
documented stub + deterministic mock so the flow runs offline, and a real
Firecrawl path that activates if `FIRECRAWL_API_KEY` is set. The
**selection / summarisation / responsible-use** strategy is described in
`web_research.py` and `docs/DESIGN.md`.

---

## Project layout
```
ai-content-assistant/
├── README.md
├── requirements.txt
├── config.py            # all tunable settings + stopping rule
├── main.py              # CLI entry point → outputs/sample_run.md
├── app.py               # optional Streamlit demo
├── docs/DESIGN.md       # architecture, workflow, trade-offs
├── src/
│   ├── ingest.py        # 1. PDF → chunk → embed → FAISS (TF-IDF fallback)
│   ├── retriever.py     # 2. RAG retrieval
│   ├── llm.py           # pluggable LLM (mock/gemini/groq/claude/ollama)
│   ├── ideas.py         # 3. idea generation + selection
│   ├── generator.py     # 4. draft + revise
│   ├── evaluator.py     # 5. self-evaluation + clarify
│   ├── improver.py      # 6. improvement loop + stopping rule
│   ├── web_research.py  # 7. web research (stub + strategy)
│   ├── image_prompt.py  # 8. image prompt
│   └── pipeline.py      # orchestrator
├── data/software-testing-guide-book.pdf   # sample knowledge base
└── outputs/sample_run.md                  # sample input + output
```
