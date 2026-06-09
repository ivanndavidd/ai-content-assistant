"""
Central configuration for the AI Content Assistant.

All knobs live here so the pipeline behaviour (model, RAG, evaluation
thresholds, stopping rule) can be tuned without touching module code.

Secrets are read from environment variables so no API key is ever
committed to the repo.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

# --- Load secrets from a local .env file (if present) ----------------------
# This lets you keep GEMINI_API_KEY etc. in a .env file instead of typing
# them on the command line every run. .env is gitignored, so keys stay local.
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass  # dotenv optional; env vars still work without it

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
INDEX_DIR = ROOT / ".index"          # persisted FAISS index + chunk metadata

KB_PDF = DATA_DIR / "kebijakan-moneter-rupiah-bi.pdf"


def list_kb_files():
    """Return all PDF documents available in the data/ folder (for the UI)."""
    return sorted(DATA_DIR.glob("*.pdf"))


def index_dir_for(pdf_path) -> "Path":
    """A per-document index folder, so switching KB never rebuilds the other."""
    from pathlib import Path
    name = Path(pdf_path).stem
    return INDEX_DIR / name


# --- LLM provider ----------------------------------------------------------
# Choose with env var LLM_PROVIDER. Supported:
#   "mock"   -> no API key needed, deterministic templated output (default)
#   "gemini" -> Google Gemini   (free tier)  needs GEMINI_API_KEY
#   "groq"   -> Groq            (free tier)  needs GROQ_API_KEY
#   "claude" -> Anthropic Claude             needs ANTHROPIC_API_KEY
#   "ollama" -> local Ollama server          needs Ollama running locally
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").lower()

# Default model per provider (override with LLM_MODEL).
_DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash",
    "groq": "llama-3.1-8b-instant",
    "claude": "claude-sonnet-4-6",
    "ollama": "llama3",
    "mock": "mock-model",
}
LLM_MODEL = os.getenv("LLM_MODEL", _DEFAULT_MODELS.get(LLM_PROVIDER, "mock-model"))

LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.4"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))


# --- RAG / ingestion -------------------------------------------------------
@dataclass
class RAGConfig:
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 800          # characters per chunk
    chunk_overlap: int = 150       # overlap to preserve context across splits
    top_k: int = 5                 # chunks retrieved per query


RAG = RAGConfig()


# --- Evaluation & improvement loop -----------------------------------------
# The six criteria the test case asks for. Each scored 1-10 by the evaluator.
EVAL_CRITERIA = [
    "clarity",
    "relevance",
    "completeness",
    "accuracy",
    "actionability",
    "alignment_with_kb",
]


@dataclass
class LoopConfig:
    # Stopping rule (prevents endless improvement loops):
    pass_threshold: float = 8.0    # stop when the average score >= this
    max_iterations: int = 3        # hard cap on improvement rounds
    min_gain: float = 0.3          # stop early if a round improves < this


LOOP = LoopConfig()


# --- Default run input (the test-case example scenario) --------------------
@dataclass
class ContentRequest:
    topic: str = "Dolar vs Rupiah dan dampaknya bagi makroekonomi Indonesia"
    audience: str = ("pelaku usaha, investor ritel, dan pembaca umum yang "
                     "ingin memahami ekonomi")
    content_type: str = "Artikel"
    tone: str = "Profesional dan mudah dipahami"
    # Bahasa output yang diminta (dipakai di prompt generator/evaluator).
    language: str = "Bahasa Indonesia"
    extra_notes: str = field(default="")


DEFAULT_REQUEST = ContentRequest()
