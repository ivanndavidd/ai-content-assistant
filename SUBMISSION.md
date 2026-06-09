# Submission Guide

**Test case:** AI Content Assistant with Knowledge Base, Self-Evaluation, and
Web Research.
**Deadline:** Tue, 9 June 2026 – 4 PM · **Language:** English · **Format:** AI
prototype + PPT slide breakdown.

---

## What this submission contains

| Deliverable (asked) | Where |
|---|---|
| AI prototype (source code) | `src/`, `main.py`, `app.py`, `config.py` |
| Architecture / workflow + trade-offs | [`docs/DESIGN.md`](docs/DESIGN.md) |
| README / execution guide | [`README.md`](README.md) |
| Sample knowledge base file | `data/software-testing-guide-book.pdf` (+ a bonus economics PDF) |
| Sample input & output | `outputs/sample_run_EN_software_testing.md` (EN) · `outputs/sample_run_ID_ekonomi.md` (ID) |
| PPT slide breakdown | [`docs/PRESENTATION_OUTLINE.md`](docs/PRESENTATION_OUTLINE.md) — build slides from this |

All 7 required capabilities are implemented: ideas → KB/RAG → structured draft
→ self-evaluation (6 criteria) → improvement loop (with stopping rule) → web
research (strategy + simulated notes) → image prompt.

---

## How a reviewer runs it (no setup beyond Python)

```powershell
cd ai-content-assistant
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# runs fully offline & free in mock mode (default):
.\.venv\Scripts\python.exe main.py --kb "data/software-testing-guide-book.pdf" --topic "AI in software testing" --language "English"

# or the visual demo:
.\.venv\Scripts\python.exe -m streamlit run app.py
```
To use a real LLM, copy `.env.example` → `.env` and add a free Gemini key.

---

## Before you zip & send

1. **Remove your real API key.** Delete `.env` (it holds your Gemini key) — keep
   only `.env.example`. Regenerate the key at
   https://aistudio.google.com/app/apikey to be safe.
2. **Exclude heavy/generated folders** from the zip: `.venv/`, `.index/`,
   `__pycache__/`. (They rebuild automatically.)
3. Keep: `src/`, `data/`, `outputs/`, `docs/`, `main.py`, `app.py`,
   `config.py`, `requirements.txt`, `README.md`, `SUBMISSION.md`,
   `.env.example`, `.gitignore`.
4. Build the PPT (~10 slides) from `docs/PRESENTATION_OUTLINE.md`.

---

## Two scenarios to highlight

- **English (required):** AI in software testing — shows the improvement loop
  lifting a draft from 7.83 → 9.67.
- **Bahasa Indonesia (bonus):** Dolar vs Rupiah — same pipeline, different
  document + language, proving the KB is swappable and the system multilingual.
