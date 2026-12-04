"""
The only file in the project that talks to the LLM (Groq API).
Keeping it in one place means switching models or providers is a one-file change.
"""
import time

from groq import Groq, RateLimitError

import config

_client = None  # created lazily so importing this file never needs a key

# Returned instead of an answer when the call fails, so callers can check for it
LLM_ERROR_MESSAGE = "Sorry, the AI service is not available right now. Please try again later."
RATE_LIMIT_MESSAGE = ("The free AI quota (Groq free tier) is used up for the moment. "
                      "Please try again in a few minutes.")
LLM_ERRORS = (LLM_ERROR_MESSAGE, RATE_LIMIT_MESSAGE)


def get_client() -> Groq:
    """Return one shared Groq client."""
    global _client
    if _client is None:
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def call_model(model: str, messages: list[dict], retries: int = 2) -> str:
    """One chat completion call. Raises on errors; the caller decides what to do."""
    extra = {}
    if "gpt-oss" in model:
        # gpt-oss "thinks" before answering; low effort is enough for our short,
        # source-based tasks and saves a lot of the free-tier daily token quota
        extra["reasoning_effort"] = "low"
    response = get_client().with_options(max_retries=retries).chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,  # low temperature: we want factual, repeatable answers
        **extra,
    )
    return response.choices[0].message.content or ""


def call_with_fallback(messages: list[dict]) -> str:
    """Try the main model; if its free quota is used up, try the fallback model
    once (each Groq model has its own quota, so this doubles the free budget)."""
    fallback = config.LLM_FALLBACK_MODEL
    has_fallback = bool(fallback) and fallback != config.LLM_MODEL
    try:
        # With a fallback, don't let the SDK wait and retry on a rate limit
        # (it can wait up to a minute); switch to the fallback model at once.
        return call_model(config.LLM_MODEL, messages, retries=0 if has_fallback else 2)
    except RateLimitError as error:
        if not has_fallback:
            raise
        print(f"Rate limit on {config.LLM_MODEL}, trying {fallback}: {error}")
        return call_model(fallback, messages)


def ask_llm_timed(prompt: str, system: str = "") -> tuple[str, float]:
    """Send a prompt to the LLM and return (answer_text, seconds_taken)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    start = time.time()
    try:
        text = call_with_fallback(messages)
    except RateLimitError as error:
        # Free tier: too many tokens per minute or per day. Say so clearly.
        print(f"LLM rate limit reached: {error}")
        text = RATE_LIMIT_MESSAGE
    except Exception as error:
        # Never crash the app because the LLM is down or the key is wrong
        print(f"LLM call failed: {error}")
        text = LLM_ERROR_MESSAGE
    return text.strip(), round(time.time() - start, 2)


def ask_llm(prompt: str, system: str = "") -> str:
    """Send a prompt to the LLM and return only the answer text."""
    text, seconds = ask_llm_timed(prompt, system)
    print(f"LLM responded in {seconds}s")
    return text


if __name__ == "__main__":
    print(ask_llm("Say hello"))
