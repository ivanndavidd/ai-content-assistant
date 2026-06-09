"""
Pluggable LLM layer.

One `complete(system, prompt)` interface, several back-ends chosen via
config.LLM_PROVIDER:

    mock    - no API key, deterministic templated output (default).
              Lets anyone run the full pipeline & architecture for free.
    gemini  - Google Gemini  (free tier)   needs GEMINI_API_KEY
    groq    - Groq           (free tier)   needs GROQ_API_KEY
    claude  - Anthropic Claude             needs ANTHROPIC_API_KEY
    ollama  - local Ollama server          needs Ollama running

The rest of the pipeline never imports a vendor SDK directly — it only
calls `get_llm().complete(...)`, so swapping providers is a config change.
"""
from __future__ import annotations

import os
import json
import re
from typing import Optional

import config


class BaseLLM:
    name = "base"

    def complete(self, prompt: str, system: str = "") -> str:
        raise NotImplementedError

    def complete_json(self, prompt: str, system: str = "") -> dict:
        """Call the model and best-effort parse a JSON object from the reply."""
        raw = self.complete(prompt, system)
        return _extract_json(raw)


# --------------------------------------------------------------------------
# Mock provider — deterministic, offline, free
# --------------------------------------------------------------------------
class MockLLM(BaseLLM):
    """
    Produces structured, plausible output without any network call.

    It is intentionally "good enough" to exercise every stage of the
    pipeline (ideas, draft, evaluation JSON, improvement, image prompt)
    so reviewers can see the architecture working end-to-end for free.
    """
    name = "mock"

    def complete(self, prompt: str, system: str = "") -> str:
        p = prompt.lower()
        if "return ideas" in p or "content ideas" in p:
            return self._ideas()
        if "score" in p and "criteria" in p:
            return self._evaluation(prompt)
        if "image prompt" in p:
            return self._image_prompt()
        if "improve" in p or "revise" in p:
            return self._article(prompt, improved=True)
        return self._article(prompt)

    # -- canned generators -------------------------------------------------
    def _ideas(self) -> str:
        return json.dumps({"ideas": [
            {"title": "Where AI Actually Helps in the Test Pipeline",
             "angle": "Map AI to concrete stages: test design, generation, "
                      "flaky-test triage, and reporting.",
             "why": "Grounds hype in the real QA workflow."},
            {"title": "From Test Cases to Test Intelligence",
             "angle": "How AI augments black-box & white-box techniques from "
                      "the knowledge base rather than replacing them.",
             "why": "Ties directly to KB fundamentals."},
            {"title": "A Pragmatic AI-in-Testing Adoption Playbook",
             "angle": "Risk-aware rollout for QA, DevOps and managers.",
             "why": "Speaks to all three audiences."},
        ]}, indent=2)

    def _article(self, prompt: str, improved: bool = False) -> str:
        note = ("\n\n> _Revised: tightened claims, added a metrics section, "
                "and grounded each section in the testing fundamentals._"
                if improved else "")
        return f"""# AI in Software Testing: A Practical Guide for QA, DevOps, and Engineering Managers

## Introduction
Software testing has always been about managing risk under time pressure.
AI does not change that goal — it changes the leverage available to reach it.
This article maps where AI genuinely helps across the test lifecycle, grounded
in established testing fundamentals (verification, white-box and black-box
techniques, defect management, and metrics).

## Where AI Fits in the Test Lifecycle
- **Test design:** suggest equivalence partitions and boundary values from
  requirements, accelerating black-box case design.
- **Test generation:** draft unit and integration tests, leaving engineers to
  review intent and edge cases.
- **Triage:** cluster failures and flag likely flaky tests to cut noise.
- **Reporting:** summarise defect trends and quality metrics for stakeholders.

## Keeping Humans in the Loop
AI proposes; engineers decide. Reviews, walkthroughs and inspections remain the
backbone of quality. Treat AI output as a draft that must pass the same exit
criteria as any other test artifact.

## Metrics That Matter
Track escaped defects, mean-time-to-detect, and flaky-test rate before and after
introducing AI so adoption is evidence-based, not faith-based.

## Conclusion
Used deliberately, AI compresses the busywork of testing and frees engineers for
judgment-heavy work. Start small, measure, and keep verification human-owned.{note}
"""

    def _evaluation(self, prompt: str) -> str:
        improved = "revised" in prompt.lower() or "improve" in prompt.lower()
        base = 8.6 if improved else 7.0
        scores = {
            "clarity": base + 0.2,
            "relevance": base,
            "completeness": base - 0.5 if not improved else base,
            "accuracy": base + 0.1,
            "actionability": base - 0.3 if not improved else base + 0.1,
            "alignment_with_kb": base - 0.4 if not improved else base,
        }
        return json.dumps({
            "scores": {k: round(min(10, v), 1) for k, v in scores.items()},
            "weaknesses": ([] if improved else [
                "Could cite more specific techniques from the knowledge base.",
                "Add a short metrics section to make it actionable.",
            ]),
            "suggestions": ([] if improved else [
                "Reference equivalence partitioning / boundary value analysis.",
                "Add concrete quality metrics to track adoption.",
            ]),
        }, indent=2)

    def _image_prompt(self) -> str:
        return json.dumps({"image_prompt":
            "A clean, modern editorial illustration of a QA engineer collaborating "
            "with an AI assistant at a dual-monitor workstation: one screen shows a "
            "test pipeline with green and red checks, the other shows an AI panel "
            "suggesting test cases. Flat vector style, professional blue-and-teal "
            "palette, soft lighting, no text, 16:9."}, indent=2)


# --------------------------------------------------------------------------
# Real providers
# --------------------------------------------------------------------------
class GeminiLLM(BaseLLM):
    name = "gemini"

    def __init__(self):
        from google import genai
        self._genai = genai
        self._client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def complete(self, prompt: str, system: str = "") -> str:
        import time
        from google.genai import types
        from google.genai import errors as genai_errors
        cfg = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=config.LLM_TEMPERATURE,
            max_output_tokens=config.LLM_MAX_TOKENS)
        last_err = None
        for attempt in range(4):  # retry transient 503 "high demand"
            try:
                resp = self._client.models.generate_content(
                    model=config.LLM_MODEL, contents=prompt, config=cfg)
                return resp.text
            except genai_errors.ServerError as e:  # 5xx -> back off and retry
                last_err = e
                wait = 2 ** attempt
                print(f"[llm] Gemini busy ({e.code}); retrying in {wait}s "
                      f"(attempt {attempt + 1}/4)")
                time.sleep(wait)
        raise last_err


class GroqLLM(BaseLLM):
    name = "groq"

    def __init__(self):
        from groq import Groq
        self._client = Groq(api_key=os.environ["GROQ_API_KEY"])

    def complete(self, prompt: str, system: str = "") -> str:
        msgs = ([{"role": "system", "content": system}] if system else []) + \
               [{"role": "user", "content": prompt}]
        resp = self._client.chat.completions.create(
            model=config.LLM_MODEL, messages=msgs,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS)
        return resp.choices[0].message.content


class ClaudeLLM(BaseLLM):
    name = "claude"

    def __init__(self):
        import anthropic
        self._client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    def complete(self, prompt: str, system: str = "") -> str:
        resp = self._client.messages.create(
            model=config.LLM_MODEL,
            max_tokens=config.LLM_MAX_TOKENS,
            temperature=config.LLM_TEMPERATURE,
            system=system or "You are a helpful expert content assistant.",
            messages=[{"role": "user", "content": prompt}])
        return "".join(block.text for block in resp.content
                       if getattr(block, "type", "") == "text")


class OllamaLLM(BaseLLM):
    name = "ollama"

    def __init__(self):
        self._host = os.getenv("OLLAMA_HOST", "http://localhost:11434")

    def complete(self, prompt: str, system: str = "") -> str:
        import requests
        resp = requests.post(f"{self._host}/api/generate", json={
            "model": config.LLM_MODEL,
            "prompt": prompt, "system": system, "stream": False,
            "options": {"temperature": config.LLM_TEMPERATURE}}, timeout=120)
        resp.raise_for_status()
        return resp.json()["response"]


# --------------------------------------------------------------------------
# Factory
# --------------------------------------------------------------------------
_PROVIDERS = {
    "mock": MockLLM,
    "gemini": GeminiLLM,
    "groq": GroqLLM,
    "claude": ClaudeLLM,
    "ollama": OllamaLLM,
}

_cached: Optional[BaseLLM] = None


def get_llm() -> BaseLLM:
    """Return the configured provider, falling back to mock on any error."""
    global _cached
    if _cached is not None:
        return _cached
    provider = config.LLM_PROVIDER
    try:
        _cached = _PROVIDERS.get(provider, MockLLM)()
        if provider != "mock":
            print(f"[llm] using provider '{provider}' (model {config.LLM_MODEL})")
    except Exception as e:  # missing key/sdk -> graceful fallback
        print(f"[llm] provider '{provider}' unavailable ({e}); using mock.")
        _cached = MockLLM()
    return _cached


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply, tolerant of fences."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    return {"_raw": text}
