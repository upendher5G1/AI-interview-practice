import json
import logging

from django.conf import settings

logger = logging.getLogger("ai")


class AIServiceError(Exception):
    """Raised for any AI-call failure the caller should handle gracefully."""


class AIServiceUnavailable(AIServiceError):
    """Raised when no API key is configured — a known, expected state in dev/demo."""


def call_ai(system_prompt, user_prompt, max_tokens=1500):
    """
    Calls the Anthropic API with a system + user prompt and returns the raw
    text response. Callers that need structured data should use
    call_ai_json() instead, which validates the response is parseable JSON.

    Raises AIServiceUnavailable if no API key is configured, and
    AIServiceError for any other failure (timeout, rate limit, API error).
    Callers are expected to catch these and fall back gracefully — never
    let an AI failure crash a user-facing request.
    """
    api_key = getattr(settings, "ANTHROPIC_API_KEY", "")
    if not api_key:
        raise AIServiceUnavailable(
            "ANTHROPIC_API_KEY is not configured. Set it in your .env to enable AI features."
        )

    try:
        import anthropic
    except ImportError as exc:
        raise AIServiceError("The 'anthropic' package is not installed.") from exc

    try:
        client = anthropic.Anthropic(
            api_key=api_key,
            timeout=getattr(settings, "AI_REQUEST_TIMEOUT_SECONDS", 30),
        )
        response = client.messages.create(
            model=getattr(settings, "AI_MODEL", "claude-sonnet-4-6"),
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text_parts = [block.text for block in response.content if block.type == "text"]
        return "".join(text_parts)

    except anthropic.APITimeoutError as exc:
        logger.warning("AI request timed out")
        raise AIServiceError("The AI request timed out. Please try again.") from exc
    except anthropic.RateLimitError as exc:
        logger.warning("AI rate limit hit")
        raise AIServiceError("AI service is rate-limited right now. Please try again shortly.") from exc
    except anthropic.APIStatusError as exc:
        logger.error("AI API error: %s", exc)
        raise AIServiceError(f"AI service returned an error (status {exc.status_code}).") from exc
    except Exception as exc:
        logger.exception("Unexpected AI service failure")
        raise AIServiceError("Unexpected error calling the AI service.") from exc


def call_ai_json(system_prompt, user_prompt, max_tokens=1500):
    """
    Like call_ai(), but parses and returns the response as a dict.
    Raises AIServiceError if the response isn't valid JSON — callers should
    treat this the same as any other AI failure and fall back gracefully.
    """
    raw_text = call_ai(system_prompt, user_prompt, max_tokens=max_tokens)
    cleaned = raw_text.strip()

    # Models sometimes wrap JSON in markdown fences despite instructions not to.
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.error("AI response was not valid JSON: %s", raw_text[:500])
        raise AIServiceError("AI service returned an unexpected response format.") from exc
