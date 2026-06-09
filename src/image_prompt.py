"""
Module 8 — Image prompt generator.

Produce one image-generation prompt that represents the final article.
(Actual image rendering is optional per the test case.)
"""
from __future__ import annotations

import config
from src.llm import get_llm

SYSTEM = ("You write concise, vivid prompts for text-to-image models. "
          "You respond in valid JSON.")


def generate_image_prompt(final_article: str,
                          request: config.ContentRequest) -> str:
    excerpt = final_article[:1500]
    prompt = f"""Based on this article (topic: {request.topic}), write ONE
text-to-image prompt that captures its theme for a professional audience.

Constraints: editorial/illustrative style, no text in the image, specify
composition, style, palette and aspect ratio.

Article excerpt:
{excerpt}

Return JSON: {{"image_prompt": "..."}}"""
    data = get_llm().complete_json(prompt, SYSTEM)
    return data.get("image_prompt",
                    "Professional editorial illustration representing "
                    f"{request.topic}, flat vector style, blue-teal palette, "
                    "no text, 16:9.")
