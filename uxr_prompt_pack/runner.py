"""Runner: fill a PromptCard, optionally call an LLM backend, then evaluate."""
from __future__ import annotations

from typing import Any

from uxr_prompt_pack.evals import run_eval
from uxr_prompt_pack.models import EvalResult, PromptCard, PromptRun

# ---------------------------------------------------------------------------
# LLM backend adapters  (optional — only imported if the extra is installed)
# ---------------------------------------------------------------------------

def _call_openai(filled: str, hints: dict[str, Any], model: str) -> str:
    try:
        from openai import OpenAI  # type: ignore
    except ImportError as exc:
        raise ImportError("Install openai: pip install 'uxr-prompt-pack[openai]'") from exc
    client = OpenAI()
    resp = client.chat.completions.create(
        model=model or hints.get("model", "gpt-4o-mini"),
        messages=[{"role": "user", "content": filled}],
        temperature=hints.get("temperature", 0.4),
        max_tokens=hints.get("max_tokens", 2000),
    )
    return resp.choices[0].message.content or ""


def _call_anthropic(filled: str, hints: dict[str, Any], model: str) -> str:
    try:
        import anthropic  # type: ignore
    except ImportError as exc:
        raise ImportError("Install anthropic: pip install 'uxr-prompt-pack[anthropic]'") from exc
    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=model or hints.get("model", "claude-3-5-haiku-20241022"),
        max_tokens=hints.get("max_tokens", 2000),
        temperature=hints.get("temperature", 0.4),
        messages=[{"role": "user", "content": filled}],
    )
    return resp.content[0].text


def _call_gemini(filled: str, hints: dict[str, Any], model: str) -> str:
    try:
        from google import genai  # type: ignore
    except ImportError as exc:
        raise ImportError("Install google-genai: pip install 'uxr-prompt-pack[gemini]'") from exc
    client = genai.Client()
    response = client.models.generate_content(
        model=model or hints.get("model", "gemini-4-hydrogen"),
        contents=filled,
    )
    return response.text


_BACKENDS = {
    "openai": _call_openai,
    "anthropic": _call_anthropic,
    "gemini": _call_gemini,
}

AVAILABLE_BACKENDS = list(_BACKENDS.keys())


# ---------------------------------------------------------------------------
# Core runner
# ---------------------------------------------------------------------------

def run_prompt(
    card: PromptCard,
    variables: dict[str, str],
    *,
    backend: str | None = None,
    model: str = "",
    output_text: str | None = None,
) -> PromptRun:
    """Execute a prompt card.

    Parameters
    ----------
    card:
        The PromptCard to execute.
    variables:
        Dict mapping variable names → values.
    backend:
        Optional LLM backend name (``"openai"``, ``"anthropic"``, ``"gemini"``).
        If *None* and *output_text* is also *None*, the run is template-only
        (evals run against an empty string, which is expected to fail most checks).
    model:
        Override the model string passed to the backend.
    output_text:
        Pre-supplied output to evaluate (used when you want to eval an existing
        response without re-running the LLM).
    """
    filled = card.fill(**variables)

    if output_text is not None:
        raw_output = output_text
    elif backend is not None:
        fn = _BACKENDS.get(backend)
        if fn is None:
            raise ValueError(f"Unknown backend '{backend}'. Available: {AVAILABLE_BACKENDS}")
        raw_output = fn(filled, card.model_hints, model)
    else:
        raw_output = None

    eval_results: list[EvalResult] = []
    if raw_output is not None:
        for spec in card.evals:
            result = run_eval(spec.type, raw_output, spec.name, spec.params)
            eval_results.append(result)

    return PromptRun(
        prompt_name=card.name,
        prompt_version=card.version,
        filled_template=filled,
        variables_used=variables,
        output=raw_output,
        eval_results=eval_results,
    )


def eval_output(card: PromptCard, output_text: str) -> list[EvalResult]:
    """Run a card's eval suite against a pre-existing output string."""
    return [run_eval(spec.type, output_text, spec.name, spec.params) for spec in card.evals]
