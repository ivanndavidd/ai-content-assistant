"""
Render the AI Content Assistant architecture diagram to a PNG.

Run:  .venv\\Scripts\\python.exe docs\\make_architecture.py
Output: docs/architecture.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D

# --- palette ---------------------------------------------------------------
C_BG = "#ffffff"
C_INGEST = "#e8f0fe"; C_INGEST_E = "#3b6fd6"
C_PIPE = "#e7f6ec";   C_PIPE_E = "#2e9e5b"
C_LOOP = "#fff3e0";   C_LOOP_E = "#e08a00"
C_LLM = "#f3e8fd";    C_LLM_E = "#8a3ffc"
C_IO = "#f5f5f5";     C_IO_E = "#888888"
C_TEXT = "#1a1a1a"

fig, ax = plt.subplots(figsize=(15, 9.2), dpi=160)
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
fig.patch.set_facecolor(C_BG)


def box(x, y, w, h, text, fc, ec, fs=10, bold=False, round_=0.025):
    # Plain rounded rectangle drawn with a fixed corner radius (no mutation
    # scaling, which was rendering as stray curved lines).
    p = FancyBboxPatch((x + 0.4, y + 0.4), w - 0.8, h - 0.8,
                       boxstyle="round,pad=0.4,rounding_size=0.8",
                       linewidth=1.5, edgecolor=ec, facecolor=fc,
                       mutation_aspect=1.0)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=C_TEXT, fontweight="bold" if bold else "normal",
            wrap=True)


def panel(x, y, w, h, fc, ec):
    # Background container panel — plain rectangle, no rounding artefacts.
    ax.add_patch(Rectangle((x, y), w, h, linewidth=1.8, edgecolor=ec,
                           facecolor=fc, zorder=0))


def arrow(x1, y1, x2, y2, color="#555555", style="-|>", lw=1.8, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                 mutation_scale=14, lw=lw, color=color, linestyle=ls,
                 shrinkA=2, shrinkB=2))


# --- title -----------------------------------------------------------------
ax.text(50, 97, "AI Content Assistant — Architecture", ha="center",
        fontsize=18, fontweight="bold", color=C_TEXT)
ax.text(50, 93.3, "Knowledge Base (RAG) · Pluggable LLM · Self-Evaluation & Improvement Loop",
        ha="center", fontsize=10.5, color="#555555")

# --- input -----------------------------------------------------------------
box(2, 84, 22, 7, "INPUT\nTopic · Audience · Tone · Language", C_IO, C_IO_E, 9.5, bold=True)

# ============================================================= INGEST block
panel(1.5, 50, 30, 30, "#f4f8ff", C_INGEST_E)
ax.text(16.5, 77, "① KNOWLEDGE BASE  (Ingest + RAG)", ha="center",
        fontsize=10.5, fontweight="bold", color=C_INGEST_E)

box(4, 69.5, 24, 5, "PDF document (knowledge base)", C_INGEST, C_INGEST_E, 8.7)
box(4, 63.5, 24, 5, "Chunk  ·  800 chars / 150 overlap", C_INGEST, C_INGEST_E, 8.7)
box(4, 57.5, 24, 5, "Embed  ·  all-MiniLM-L6-v2 (local)", C_INGEST, C_INGEST_E, 8.7)
box(4, 51.5, 24, 5, "FAISS vector index  (TF-IDF fallback)", C_INGEST, C_INGEST_E, 8.7)
for yy in (69.5, 63.5, 57.5):
    arrow(16, yy, 16, yy - 1.0, C_INGEST_E)

# retrieve label
ax.text(16.5, 48.0, "Retrieve top-5 relevant chunks  (with [KB p.N] citations)",
        ha="center", fontsize=8.2, style="italic", color="#3b6fd6")

# ============================================================= PIPELINE
px = 36
panel(px - 0.5, 14, 40, 78, "#f3fbf6", C_PIPE_E)
ax.text(px + 19.5, 89, "ORCHESTRATOR  (pipeline.py)", ha="center",
        fontsize=10.5, fontweight="bold", color=C_PIPE_E)

steps = [
    ("②  Generate ideas  →  select best (KB-grounded)", 82),
    ("③  Write structured draft  (cites KB)", 73.5),
    ("④  Self-evaluate  ·  6 criteria, score 1–10", 65),
]
for t, yy in steps:
    box(px + 2, yy, 35, 6, t, C_PIPE, C_PIPE_E, 8.6)
arrow(px + 19.5, 82, px + 19.5, 79.5, C_PIPE_E)
arrow(px + 19.5, 73.5, px + 19.5, 71.0, C_PIPE_E)

# ---- improvement loop (highlighted) ----
panel(px + 1, 44, 37, 18.5, C_LOOP, C_LOOP_E)
ax.text(px + 19.5, 60.2, "⑤  IMPROVEMENT LOOP", ha="center", fontsize=9.6,
        fontweight="bold", color=C_LOOP_E)
box(px + 3.5, 52.5, 14.5, 5.2, "Evaluate", "#fff8ee", C_LOOP_E, 8.4)
box(px + 21, 52.5, 14.5, 5.2, "Revise draft", "#fff8ee", C_LOOP_E, 8.4)
arrow(px + 18, 55.1, px + 21, 55.1, C_LOOP_E)            # eval -> revise
arrow(px + 21, 53.4, px + 18, 53.4, C_LOOP_E, ls="--")   # revise -> eval (loop)
ax.text(px + 19.5, 49.4,
        "Stop when:  avg ≥ 8.0   OR   3 iterations   OR   gain < 0.3",
        ha="center", fontsize=7.8, color="#9a5a00")
ax.text(px + 19.5, 46.6, "(guaranteed to terminate — no endless loop)",
        ha="center", fontsize=7.2, style="italic", color="#9a5a00")
arrow(px + 19.5, 65, px + 19.5, 62.5, C_PIPE_E)

steps2 = [
    ("⑥  Web research  ·  enrich + cite (Firecrawl-ready)", 36),
    ("⑦  Final content  (KB + web grounded)", 28),
    ("⑧  Image prompt  (for the final article)", 20),
]
for t, yy in steps2:
    box(px + 2, yy, 35, 6, t, C_PIPE, C_PIPE_E, 8.6)
arrow(px + 19.5, 44, px + 19.5, 42.0, C_LOOP_E)
arrow(px + 19.5, 36, px + 19.5, 34.0, C_PIPE_E)
arrow(px + 19.5, 28, px + 19.5, 26.0, C_PIPE_E)

# ============================================================= LLM block
lx = 80
panel(lx - 1, 50, 19, 30, "#faf5ff", C_LLM_E)
ax.text(lx + 8.5, 77, "PLUGGABLE LLM", ha="center", fontsize=10.5,
        fontweight="bold", color=C_LLM_E)
for i, name in enumerate(["mock  (offline, free)", "Gemini", "Groq",
                          "Claude", "Ollama (local)"]):
    box(lx + 1, 70.5 - i * 4.2, 15, 3.4, name, C_LLM, C_LLM_E, 8.2)
ax.text(lx + 8.5, 51.6, "one interface ·\nswap via config / .env", ha="center",
        fontsize=7.4, style="italic", color="#7a2fd0")

# ============================================================= OUTPUT
panel(lx - 1, 18, 19, 26, "#fafafa", C_IO_E)
ax.text(lx + 8.5, 41.5, "OUTPUT REPORT", ha="center", fontsize=10,
        fontweight="bold", color="#555555")
out_items = ["Content ideas", "Selected idea", "Draft", "Evaluation",
             "Improved content", "Web research", "Final article", "Image prompt"]
for i, it in enumerate(out_items):
    ax.text(lx + 1.5, 38.3 - i * 2.5, f"• {it}", ha="left", fontsize=8, color=C_TEXT)

# --- cross connections (kept minimal & clean) ------------------------------
arrow(13, 84, 13, 80.2, C_IO_E)                       # input -> KB block top
arrow(24, 87.5, px + 5, 86.0, C_PIPE_E)               # input -> orchestrator

# KB retrieval -> orchestrator (one clean arrow into the pipeline edge)
arrow(31.5, 47.5, px - 0.5, 47.5, "#3b6fd6", lw=2.0, ls=":")
ax.text(33.4, 45.6, "RAG context", fontsize=7.4, style="italic", color="#3b6fd6")

# orchestrator <-> LLM (one clean double arrow on the shared edge)
arrow(px + 39.5, 60, lx - 1, 60, "#8a3ffc", lw=2.0, ls=":")
arrow(lx - 1, 57.5, px + 39.5, 57.5, "#8a3ffc", lw=2.0, ls=":")
ax.text((px + 39.5 + lx) / 2, 62.0, "LLM calls", fontsize=7.4,
        style="italic", color="#8a3ffc", ha="center")

# orchestrator -> output report (main flow)
arrow(px + 39.5, 23, lx - 1, 30, "#555555", lw=2.0)

# --- legend ----------------------------------------------------------------
legend = [
    Line2D([0], [0], color="#555555", lw=1.8, label="main data flow"),
    Line2D([0], [0], color="#3b6fd6", lw=1.3, ls=":", label="RAG retrieval (KB context)"),
    Line2D([0], [0], color="#8a3ffc", lw=1.0, ls=":", label="LLM calls"),
    Line2D([0], [0], color=C_LOOP_E, lw=1.8, ls="--", label="improvement loop"),
]
ax.legend(handles=legend, loc="lower left", bbox_to_anchor=(0.005, 0.005),
          fontsize=8, frameon=True, framealpha=0.9, ncol=2)

out = Path(__file__).parent / "architecture.png"
plt.tight_layout()
plt.savefig(out, dpi=160, bbox_inches="tight", facecolor=C_BG)
print(f"Saved: {out}")
