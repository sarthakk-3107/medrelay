import os
import json
import logging
import asyncio
from typing import Any, Optional
from dataclasses import dataclass

import httpx

logger = logging.getLogger("ai_service")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = "https://api.openai.com/v1/chat/completions"
MAX_RETRIES = 3
TIMEOUT_SECONDS = 30


@dataclass
class LLMResponse:
    content: str
    model: str
    usage: dict
    success: bool
    error: str = ""


async def call_openai(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 1000,
) -> LLMResponse:
    """Call OpenAI API with retry logic and exponential backoff."""

    if not OPENAI_API_KEY:
        return LLMResponse(
            content="",
            model=OPENAI_MODEL,
            usage={},
            success=False,
            error="OPENAI_API_KEY not set",
        )

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                response = await client.post(
                    OPENAI_BASE_URL, headers=headers, json=payload
                )

                if response.status_code == 200:
                    data = response.json()
                    return LLMResponse(
                        content=data["choices"][0]["message"]["content"],
                        model=data.get("model", OPENAI_MODEL),
                        usage=data.get("usage", {}),
                        success=True,
                    )

                if response.status_code == 429:
                    # Rate limited — wait and retry
                    wait = 2 ** attempt
                    logger.warning(f"Rate limited by OpenAI. Retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})")
                    await asyncio.sleep(wait)
                    continue

                if response.status_code >= 500:
                    wait = 2 ** attempt
                    logger.warning(f"OpenAI server error {response.status_code}. Retrying in {wait}s")
                    await asyncio.sleep(wait)
                    continue

                # Client error (400, 401, etc.) — don't retry
                return LLMResponse(
                    content="",
                    model=OPENAI_MODEL,
                    usage={},
                    success=False,
                    error=f"OpenAI API error {response.status_code}: {response.text[:200]}",
                )

        except httpx.TimeoutException:
            logger.warning(f"OpenAI timeout (attempt {attempt}/{MAX_RETRIES})")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(2 ** attempt)
                continue
            return LLMResponse(
                content="", model=OPENAI_MODEL, usage={},
                success=False, error="OpenAI request timed out after all retries",
            )

        except Exception as e:
            logger.error(f"Unexpected error calling OpenAI: {e}")
            return LLMResponse(
                content="", model=OPENAI_MODEL, usage={},
                success=False, error=str(e),
            )

    return LLMResponse(
        content="", model=OPENAI_MODEL, usage={},
        success=False, error="Max retries exceeded",
    )


def parse_json_response(raw: str) -> Optional[dict]:
    """Safely parse JSON from LLM response, handling markdown fences."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        # Remove ```json ... ``` wrapper
        lines = cleaned.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cleaned = "\n".join(lines)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.error(f"Failed to parse LLM JSON: {cleaned[:200]}")
        return None
