import asyncio
import json
import re
from openai import AsyncOpenAI
from app.config import get_settings
from app.core.regex_engine import RegexHit

_SYSTEM = """You are a security expert specializing in credential and secret detection in source code.

Analyze the code snippet and determine if it contains a real credential, secret, or sensitive value.

Respond ONLY with raw JSON — no markdown fences, no explanation:
{"is_credential": boolean, "severity": "high"|"medium"|"low", "confidence": 0.0-1.0, "reason": string}

NOT a credential: placeholders (your-key-here, CHANGE_ME, xxx, example, test, fake, dummy),
env var references (${KEY}, process.env.KEY, os.environ['KEY']), template strings.

IS a credential: randomly-generated strings matching known formats, hardcoded values with correct
entropy for that credential type, real connection strings with actual hostnames."""


def _user_prompt(hit: RegexHit) -> str:
    ctx = "\n".join(hit.context_lines)
    return (
        f"File: {hit.file}\n"
        f"Detected pattern: {hit.credential_type}\n"
        f"Line: {hit.line_number}\n\n"
        f"Context:\n```\n{ctx}\n```\n\n"
        f"Matched text: {hit.matched_value}\n\n"
        "Is this a real credential?"
    )


def _make_client() -> tuple[AsyncOpenAI, str]:
    s = get_settings()
    if s.llm_provider == "openrouter":
        return (
            AsyncOpenAI(api_key=s.openrouter_api_key, base_url="https://openrouter.ai/api/v1"),
            s.openrouter_model,
        )
    raise ValueError(f"Unsupported llm_provider: {s.llm_provider}")


def _extract_text(choice) -> str | None:
    """Return the text content from a choice, handling reasoning-only models."""
    content = choice.message.content
    if content:
        return content
    # Reasoning models (e.g. minimax-m2.7) may return None content but populate
    # a 'reasoning' field with the full response including the JSON answer.
    raw_msg = choice.message.model_dump()
    for field in ("reasoning", "reasoning_content"):
        val = raw_msg.get(field)
        if val:
            # Extract JSON block from anywhere in the reasoning text
            m = re.search(r"\{[^{}]*\"is_credential\"[^{}]*\}", val, re.DOTALL)
            if m:
                return m.group(0)
    return None


async def _confirm_one(hit: RegexHit, client: AsyncOpenAI, model: str) -> dict:
    try:
        resp = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": _user_prompt(hit)},
            ],
            # Reasoning models need extra budget; 1024 covers thinking + JSON output
            max_tokens=1024,
            temperature=0.1,
        )
        raw = _extract_text(resp.choices[0])
        if not raw:
            raise ValueError("empty response from model")
        raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
        raw = re.sub(r"\s*```$", "", raw)
        return json.loads(raw)
    except Exception as exc:
        return {"is_credential": True, "severity": hit.severity, "confidence": 0.5, "reason": f"LLM unavailable: {exc}"}


async def confirm_findings(hits: list[RegexHit], concurrency: int = 5) -> list[dict]:
    if not hits:
        return []
    client, model = _make_client()
    sem = asyncio.Semaphore(concurrency)

    async def bounded(hit: RegexHit) -> dict:
        async with sem:
            return await _confirm_one(hit, client, model)

    return await asyncio.gather(*[bounded(h) for h in hits])
