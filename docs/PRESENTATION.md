# Presentation Guide — AI Content Assistant
### Full slide content + plain-language explanations + speaker notes

How to use this file:
- **[SLIDE]** = the text/visual you put on the PowerPoint slide (keep it short).
- **[EXPLAIN]** = a deeper, plain-language explanation of every technical term —
  read it to understand it yourself, and use it to answer the panel's questions.
- **[SAY]** = a natural script of what to say out loud while the slide is shown.

The submission language is **English**, so slide text and speaker notes are in
English. All numbers come from the real runs in `outputs/`.

Total: ~13 slides. Slides 4–8 are the technical heart — spend the most time there.

---

## Slide 1 — Title

**[SLIDE]**
- **AI Content Assistant**
- *Knowledge Base (RAG) · Self-Evaluation · Improvement Loop · Web Research · Image Prompt*
- Recruitment Test Case — AI Engineer
- Your name · 9 June 2026

**[SAY]**
"Good [morning]. This is my solution for the AI Content Assistant test case. It's
a working prototype that takes a topic and produces a high-quality article that
is grounded in an internal document, and — importantly — it checks and improves
its own writing before finishing. I'll cover the problem, the architecture, how
each piece works, the results, and the trade-offs I made."

---

## Slide 2 — The Problem & The Goal

**[SLIDE]**
- A company wants an AI that turns a **topic** into a **high-quality article**,
  using their **own internal document** as the reference.
- Seven required capabilities:
  1. Generate content ideas
  2. Use a knowledge base (RAG)
  3. Create structured content
  4. Self-evaluate the draft
  5. Improve it when weak
  6. Add web research
  7. Generate an image prompt
- Example scenario: *"AI in software testing"* for QA / DevOps / engineering managers,
  using a 143-page testing guidebook as the knowledge base.

**[EXPLAIN]**
The key word is *grounded*. A normal chatbot writes from generic memory and can
invent facts. This assistant must write **from the company's own document** and
be able to prove it (citations). On top of that, it must control its own quality
— evaluate, then improve. I implemented all seven capabilities.

**[SAY]**
"The brief asks for more than a text generator. It wants content that is grounded
in the company's own documents, and quality-controlled — the AI should grade and
improve its own work. There are seven required capabilities, listed here. The
example scenario writes an article about AI in software testing, using a 143-page
guidebook as the source. My prototype implements all seven."

---

## Slide 3 — The Big Picture (Architecture)

**[SLIDE]** — paste **`docs/architecture.png`** (ready-made diagram). Three pillars labelled:
- **Knowledge base (RAG):** ingest → chunk → embed → FAISS
- **Pluggable LLM:** mock / Gemini / Groq / Claude / Ollama
- **Evaluate → Improve loop:** with a stopping rule

**[EXPLAIN]**
Two quick definitions the whole talk depends on:
- **KB = Knowledge Base** — the internal document the AI is allowed to use as its
  trusted source of truth. In this project it's a PDF.
- **RAG = Retrieval-Augmented Generation** — before writing, the system *retrieves*
  the most relevant pieces of the KB and gives them to the model. It's like an
  **open-book exam**: look up the relevant pages first, then write using them.

**[SAY]**
"Here's the whole system on one slide. Two terms first, because everything builds
on them. 'KB' is the Knowledge Base — the internal document the AI relies on, a
PDF in our case. 'RAG' is Retrieval-Augmented Generation — instead of writing
from memory, the assistant looks up the relevant passages from that PDF first,
then writes using them. Open-book exam, not closed-book.

The system has three pillars. On the left, the knowledge base, prepared for
search. On the right, a pluggable LLM layer, so I can switch between Gemini,
Groq, Claude, a local model, or an offline mock — without changing any pipeline
code. And in the middle, the part I'm most proud of: a loop where the AI scores
its own draft and revises it until it's good enough, with a stopping rule so it
never loops forever."

---

## Slide 4 — Step 1: INGEST (preparing the document)

**[SLIDE]**
- **Ingest** = the one-time setup that turns a raw PDF into something searchable.
- Chain: **read PDF → chunk → embed → store in vector index**
- Runs **once per document**, then cached to disk → later runs are instant.
- Tool to read the PDF: **pypdf**

**[EXPLAIN]**
*What it is:* "Ingestion" is the preparation stage. A raw PDF is just pages of
text — the computer can't search it by meaning yet. Ingestion converts it into a
searchable index, by running the next three steps (chunk → embed → store).

*How it works with your document:* I open the PDF, pull the text out page by page
(remembering the page number), then pass that text into chunking. The finished
index is saved in a `.index/` folder, so the slow part only happens once.

*Tool:* **pypdf** — a Python library that extracts the text from each PDF page.

**[SAY]**
"Step one is ingestion — the one-time prep that makes the document searchable. I
read the PDF with a library called pypdf, pulling text out page by page and
keeping track of which page each piece came from. Then that text flows into the
next three steps. The whole result is cached to disk, so this only runs once per
document; every run after that is instant."

---

## Slide 5 — Step 2: CHUNK (splitting the document)

**[SLIDE]**
- **Chunk** = split the document into small overlapping pieces.
- Settings: **800 characters per chunk, 150 characters overlap.**
- Why overlap: stops a sentence/idea being **cut in half** at a boundary.
- Result: **143 pages → 497 chunks**; each chunk keeps its **page number**.
- Tool: custom code in `src/ingest.py`.

**[EXPLAIN]**
*What it is:* A "chunk" is a small slice of the document's text. We chunk because
a 143-page PDF is **far too big** to give to an AI model in one go — models have a
limited input size, and smaller pieces are also more *precise* to search.

*How it works with your document:* I walk through the text and cut it into pieces
of ~800 characters. But a hard cut is dangerous — a key sentence might be split
across two pieces and lose its meaning. So each chunk **overlaps** the next by 150
characters: the last bit of one chunk is repeated at the start of the next. That
way no idea is ever cut in half. Every chunk also stores the page it came from,
which is what later lets the article cite "[KB p.23]".

*Analogy:* imagine tearing a long article into index cards. Overlap = re-writing
the last line of one card at the top of the next, so the thought continues
smoothly across cards.

*Tool:* custom Python in `src/ingest.py` (the `split_pages` function).

**[SAY]**
"Step two is chunking. A 143-page PDF is way too large to feed to the model at
once, so I split it into small pieces of about 800 characters each. The important
detail is the overlap — each piece shares 150 characters with the next one.
Without that, a sentence could be cut in half at a boundary and lose its meaning;
with overlap, every idea stays whole. Think of tearing an article into index
cards, repeating the last line at the top of the next card. The guidebook becomes
497 chunks, and each one remembers its page number — that's how the final article
can cite a specific page."

---

## Slide 6 — Step 3: EMBED (turning text into meaning)

**[SLIDE]**
- **Embed** = convert each chunk into a "meaning vector" (a list of numbers).
- Similar meaning → similar numbers (even if the words differ).
- Lets the computer compare **meaning**, not just keywords.
- Tool: **sentence-transformers** model `all-MiniLM-L6-v2` — runs **locally, free**.

**[EXPLAIN]**
*What it is:* An "embedding" is a list of numbers that represents the *meaning* of
a piece of text. A model reads a chunk and outputs, say, 384 numbers that capture
what it's about. The key property: two chunks with similar meaning get similar
numbers — even if they use different words ("car" and "automobile" land close
together).

*Why we need it:* Computers can't compare meaning directly, but they're great at
comparing numbers. Embeddings translate "meaning" into "numbers" so we can do
math on it — specifically, measure how *close* two texts are in meaning.

*How it works with your document:* every one of the 497 chunks is passed through
the embedding model and becomes a vector. We store all 497 vectors. Later, the
search query is embedded the exact same way, so we can compare it to every chunk.

*Analogy:* it's like giving every chunk GPS coordinates on a "map of meaning."
Chunks about the same topic end up near each other on the map.

*Tool:* the **sentence-transformers** library with the model **`all-MiniLM-L6-v2`**.
It's small (~80 MB), downloads once, and runs **on the local machine with no API
key and no cost**.

**[SAY]**
"Step three is embedding. Computers can't compare meaning directly, but they can
compare numbers — so we turn each chunk into a 'meaning vector', a list of numbers
that captures what the chunk is about. The magic property is that similar
meanings produce similar numbers, even when the words are different. It's like
giving every chunk GPS coordinates on a map of meaning, where related ideas sit
close together. I use a small open model called all-MiniLM that runs locally — so
embedding the knowledge base is completely free and offline."

---

## Slide 7 — Step 4: VECTOR DB / FAISS (fast meaning-search)

**[SLIDE]**
- **Vector DB** = a store built to find the chunks most similar in **meaning** to a query.
- We use **FAISS** (*Facebook AI Similarity Search*) — open-source, by Meta.
- Given a query, it returns the **top-5** closest chunks in **milliseconds**.
- Fallback: **TF-IDF** keyword search (scikit-learn) if embeddings aren't available.

**[EXPLAIN]**
*What it is:* A "vector database" is a specialised store for those meaning-vectors.
Its one job is to answer, very fast: *"which stored chunks are closest in meaning
to this query vector?"* It compares vectors (meaning), not keywords.

*How it works with your document:* all 497 chunk-vectors are loaded into a FAISS
index. When the assistant is about to write — say about "boundary value analysis"
— that query is embedded, and FAISS instantly returns the 5 chunks whose meaning
is closest. Those 5 chunks are dropped into the model's prompt as grounded,
citable context. We use cosine similarity (closeness of direction), which
measures meaning regardless of text length.

*Analogy:* embeddings put every chunk on a map of meaning; FAISS is the
super-fast "find the nearest landmarks to this point" lookup on that map.

*Tool:* **FAISS** (`faiss-cpu`), an open-source similarity-search library from
Meta. If FAISS or the embedding model isn't installed, the system **automatically
falls back** to **TF-IDF** (a keyword-based method from scikit-learn) so the
prototype still runs anywhere — it just degrades from meaning-search to
keyword-search.

**[SAY]**
"Step four ties it together. A vector database is a store designed to answer one
question fast: which chunks are closest in meaning to my query? I use FAISS, an
open-source library from Meta. When the model is about to write about, say,
boundary value analysis, I embed that query and ask FAISS for the five closest
chunks — it returns them in milliseconds — and those become the grounded context
in the prompt. And for resilience: if FAISS isn't available, the system quietly
falls back to a simpler keyword search, so it never crashes — it just degrades
gracefully."

**[SLIDE — optional recap visual for slides 4–7]**
```
   INGEST (once, cached)
   PDF ─read(pypdf)→ text ─chunk(800/150)→ 497 chunks ─embed(MiniLM)→ vectors ─store→ FAISS

   RETRIEVE (every query)
   query ─embed→ query vector ─search FAISS→ top-5 chunks ─→ into the LLM prompt
```

---

## Slide 8 — Generating Content (Capability b)

**[SLIDE]**
- Generates **3 distinct article ideas**, each grounded in retrieved KB context.
- **Selects** the idea the KB best supports (transparent scoring — no black box).
- Writes a **structured Markdown draft** with citations like **[KB p.23]**.
- Real selected idea (English run):
  *"Beyond the Script: Scaling 'Expert-Level' Subjective Testing with Generative AI"*

**[EXPLAIN]**
*How it works:* I send the topic plus the top KB chunks to the LLM and ask for
three different angles, not one — so we don't gamble on a single direction. Then I
score each idea by how strongly the KB supports it (sum of retrieval similarity)
and pick the best. The winning idea goes back to the LLM with fresh KB context to
write a full, structured draft that cites specific pages.

**[SAY]**
"With the document searchable, content generation begins. I ask the model for
three distinct ideas — not one — each grounded in the retrieved passages, then
pick the one the knowledge base supports best, using a transparent score rather
than a black box. Notice the real example references concepts straight from the
guidebook, like 'expert opinion' and subjective testing — that's the retrieval
working. The chosen idea is then written up as a structured draft with page
citations."

---

## Slide 9 — Self-Evaluation (Capability c)

**[SLIDE]**
- The AI grades **its own draft**, 1–10 on **6 criteria**:
  clarity · relevance · completeness · accuracy · actionability · **alignment with KB**
- Returns specific **weaknesses + suggestions** (used by the next step).
- **Human-in-the-loop:** asks clarifying questions if the request is ambiguous.
- Real initial scores: 9 / 9 / 7 / 8 / 7 / 7 → **average 7.83**

**[EXPLAIN]**
*How it works:* I send the draft back to the LLM with a strict rubric — the six
criteria from the brief — and force a JSON response with a number per criterion
plus written weaknesses and fix suggestions. Because it's structured, the next
step can act on it automatically.

*Why it's honest:* in the real run it didn't just pass itself — it flagged a true
gap: "lacks discussion of AI hallucination / bias, which contradicts the accuracy
expectation." That self-criticism is what drives improvement.

**[SAY]**
"Now the quality control. The assistant grades its own draft from 1 to 10 on the
six criteria the brief lists, and returns specific weaknesses and suggestions in a
structured format. In the real run, the first draft scored 7.83 — and notably the
model caught a genuine weakness on its own: it hadn't discussed AI hallucination
or bias risk. That honest self-critique is exactly what feeds the next step. It
also asks the user clarifying questions when the request is vague — that's the
human-in-the-loop part."

---

## Slide 10 — Improvement Loop + Stopping Rule (Capability d)

**[SLIDE]**
- Loop: **evaluate → revise → re-evaluate**, using the weaknesses found.
- **Stopping rule (guarantees it always terminates):**
  1. average score ≥ **8.0**, OR
  2. **3** iterations reached, OR
  3. score gain < **0.3** (diminishing returns)
- Real result: **Iteration 0 = 7.83 → Iteration 1 = 9.67** → stopped (passed 8.0)

**[EXPLAIN]**
*Why this slide matters most:* the brief specifically asks for a stopping rule to
"avoid endless improvement loops." Mine has three independent exits, so it's
mathematically guaranteed to stop: it stops when quality is good enough, OR after
a hard cap of 3 rounds, OR when a round barely improves anything (so we don't
waste effort chasing tiny gains).

*How it works with the real run:* the first draft scored 7.83 — below 8.0 — so the
loop fed the weaknesses back to the writer, which fixed the bias/hallucination gap
and produced a new draft scoring 9.67. That passed the threshold, so it stopped
after a single revision: one round, a real and measurable jump in quality.

**[SAY]**
"This is the heart of the project, and the part the brief calls out specifically:
how do you improve the draft without looping forever? My stopping rule has three
exits — stop when the score is good enough, or after a hard cap of three rounds,
or when a round barely improves anything. In the real run, the first draft scored
7.83, below my bar of 8.0, so it revised once — fixing that bias gap it had found
— and jumped to 9.67, which passed, so it stopped. One revision, a real measurable
improvement, and guaranteed to terminate."

---

## Slide 11 — Web Research (Capability e)

**[SLIDE]**
- The brief says a working integration is **optional** → I built the **strategy +
  topic-aware simulated notes**, with a real **Firecrawl** path ready (activates
  if a `FIRECRAWL_API_KEY` is set).
- **Responsible-use strategy (the graded part):**
  - **Selected:** query built from the topic + the evaluator's detected gaps
  - **Summarised:** each source condensed to a few atomic, **sourced** points
  - **Responsible:** keep source URLs, cross-check against the KB, never copy
    verbatim, flag low-confidence claims

**[EXPLAIN]**
*How it works:* the brief allows skipping a live integration, so I focused on the
strategy it grades. The query is built from the gaps the evaluator found, so we
research exactly what's missing. Each source is summarised into a few short,
cited points, cross-checked against the KB so we don't introduce contradictions.
The notes are **topic-aware** — for the economics document they discuss rupiah
depreciation and Fed-rate effects, not software testing. The real Firecrawl path
is wired and ready behind an API key.

**[SAY]**
"The brief says the web integration is optional but wants the strategy, so that's
what I focused on. I research exactly the gaps the evaluator flagged, summarise
each source into a few cited points, and cross-check them against the knowledge
base so nothing contradicts the source of truth. The notes adapt to the topic —
for the economics document they're about the rupiah and Fed rates. And the real
Firecrawl integration is wired up; it switches on the moment you add an API key."

---

## Slide 12 — Image Prompt + It Works on ANY Document

**[SLIDE]**
- **Image prompt (Capability f):** generates one text-to-image prompt for the
  article (style, composition, palette, aspect ratio; no text in image).
- **Bonus — same pipeline, swappable knowledge base** (dropdown in UI / `--kb` on CLI):
  - **English:** testing guidebook → AI-in-testing article (7.83 → 9.67)
  - **Bahasa Indonesia:** Bank Indonesia paper → "Dolar vs Rupiah" article (avg 8.83)
- Output language is auto-detected from the document and configurable.

**[EXPLAIN]**
The image prompt is produced from the final article so it matches its theme.
The bonus is the big proof point: the *exact same code* produced a quality article
from a completely different document, in a different language. Nothing is
hard-coded to one topic — the UI even auto-suggests topic and language by reading
the chosen document.

**[SAY]**
"Two things here. First, the assistant writes an image prompt that captures the
article's theme, ready for any image model. Second, the bonus: to prove the system
isn't hard-coded to one topic, I ran the exact same pipeline on a Bank Indonesia
document and it produced a quality article — in Bahasa Indonesia. Same code,
different document, different language. The interface even reads the document and
auto-suggests the topic and language for you."

---

## Slide 13 — Trade-offs, Demo & Wrap-up

**[SLIDE — trade-offs table]**
| Decision | I chose | Why | Trade-off |
|---|---|---|---|
| Embeddings | Local MiniLM + FAISS | Free, offline | Lower ceiling than API embeddings |
| LLM default | Mock | Reviewer runs it free, no key | Mock text is templated |
| Chunking | Fixed size + overlap | Simple, predictable | Less precise than semantic split |
| Web research | Strategy + stub | Matches "optional" scope | Not live unless key set |
| Stopping rule | 3 conditions | Guaranteed to terminate | May stop before "perfect" |

**[SLIDE — wrap-up]**
- Live demo: `streamlit run app.py` → pick document → Run pipeline
- Repo: github.com/ivanndavidd/ai-content-assistant
- All 7 capabilities implemented · 2 sample runs (EN + ID)
- With more time: API embeddings, semantic chunking, live Firecrawl, LLM-call caching

**[SAY]**
"Finally, the trade-offs — because every choice was deliberate. I defaulted to a
free, offline mock so any reviewer can run the entire architecture with zero
setup, while the same code runs a real model like Gemini with a one-line config
change. I chose simple, transparent methods over heavier ones that wouldn't pay
off in a one-week prototype. Let me show it running live, then I'm happy to take
questions. To recap: all seven capabilities are implemented and verified, and it
works across documents and languages."

---

## Live demo script (90 seconds)
1. `cd ai-content-assistant`
2. `.\.venv\Scripts\python.exe -m streamlit run app.py`
3. Pick `software-testing-guide-book.pdf` → fields auto-fill → **Run pipeline**.
   Show: the 3 ideas, the evaluation table, the **improvement loop (7.83 → 9.67)**,
   the final article, the image prompt.
4. Switch the dropdown to `kebijakan-moneter-rupiah-bi.pdf` → **Run pipeline** →
   show the Bahasa Indonesia article. Same pipeline, different document & language.

## Slide-design tips
- One idea per slide; max ~5 short lines; large font.
- Use **screenshots from your real run** (Streamlit page, evaluation table,
  improvement-loop section) instead of walls of text.
- Slides 5–7 (chunk/embed/FAISS) and 9–10 (evaluate/improve) are your strongest
  material — rehearse those most.
- Keep the `[EXPLAIN]` text in your head, not on the slide — it's for answering
  questions confidently.
```
