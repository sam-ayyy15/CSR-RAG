"""
The only file in the project that talks to the LLM (Groq API).
Keeping it in one place means switching models or providers is a one-file change.
"""
import time

from groq import Groq

import config

_client = None  # created lazily so importing this file never needs a key

# Returned instead of an answer when the call fails, so callers can check for it
LLM_ERROR_MESSAGE = "Sorry, the AI service is not available right now. Please try again later."


def get_client() -> Groq:
    """Return one shared Groq client."""
    global _client
    if _client is None:
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def ask_llm_timed(prompt: str, system: str = "") -> tuple[str, float]:
    """Send a prompt to the LLM and return (answer_text, seconds_taken)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    extra = {}
    if "gpt-oss" in config.LLM_MODEL:
        # gpt-oss "thinks" before answering; low effort is enough for our short,
        # source-based tasks and saves a lot of the free-tier daily token quota
        extra["reasoning_effort"] = "low"

    start = time.time()
    try:
        response = get_client().chat.completions.create(
            model=config.LLM_MODEL,
            messages=messages,
            temperature=0.2,  # low temperature: we want factual, repeatable answers
            **extra,
        )
        text = response.choices[0].message.content or ""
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
