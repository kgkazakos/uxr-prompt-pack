"""Rule-based output evaluators.

Every evaluator receives (output: str, params: dict) and returns an EvalResult.
No LLM is required for any of these — they are fully deterministic.
"""
from __future__ import annotations

import json
import re
from typing import Callable

from uxr_prompt_pack.models import EvalResult

# ---------------------------------------------------------------------------
# Individual evaluator functions
# ---------------------------------------------------------------------------

def _min_length(output: str, name: str, params: dict) -> EvalResult:
    chars = int(params.get("chars", 10))
    passed = len(output.strip()) >= chars
    return EvalResult(
        name=name,
        eval_type="min_length",
        passed=passed,
        score=1.0 if passed else 0.0,
        message=f"Output length {len(output.strip())} chars (min {chars})",
    )


def _max_length(output: str, name: str, params: dict) -> EvalResult:
    chars = int(params.get("chars", 10_000))
    passed = len(output.strip()) <= chars
    return EvalResult(
        name=name,
        eval_type="max_length",
        passed=passed,
        score=1.0 if passed else 0.0,
        message=f"Output length {len(output.strip())} chars (max {chars})",
    )


def _non_empty(output: str, name: str, params: dict) -> EvalResult:  # noqa: ARG001
    passed = bool(output.strip())
    return EvalResult(
        name=name,
        eval_type="non_empty",
        passed=passed,
        score=1.0 if passed else 0.0,
        message="Output is non-empty" if passed else "Output is empty",
    )


def _json_valid(output: str, name: str, params: dict) -> EvalResult:  # noqa: ARG001
    try:
        json.loads(output.strip())
        return EvalResult(name=name, eval_type="json_valid", passed=True, score=1.0, message="Output is valid JSON")
    except json.JSONDecodeError as exc:
        return EvalResult(name=name, eval_type="json_valid", passed=False, score=0.0, message=f"Invalid JSON: {exc}")


def _json_array(output: str, name: str, params: dict) -> EvalResult:
    min_items = int(params.get("min_items", 1))
    try:
        data = json.loads(output.strip())
        if not isinstance(data, list):
            return EvalResult(name=name, eval_type="json_array", passed=False, score=0.0, message="Output is not a JSON array")
        passed = len(data) >= min_items
        return EvalResult(
            name=name,
            eval_type="json_array",
            passed=passed,
            score=1.0 if passed else len(data) / max(min_items, 1),
            message=f"Array has {len(data)} items (min {min_items})",
        )
    except json.JSONDecodeError as exc:
        return EvalResult(name=name, eval_type="json_array", passed=False, score=0.0, message=f"Invalid JSON: {exc}")


def _contains_keywords(output: str, name: str, params: dict) -> EvalResult:
    keywords: list[str] = params.get("keywords", [])
    lower = output.lower()
    missing = [kw for kw in keywords if kw.lower() not in lower]
    passed = len(missing) == 0
    found = len(keywords) - len(missing)
    score = found / max(len(keywords), 1)
    msg = (
        "All required keywords found"
        if passed
        else f"Missing keywords: {missing}"
    )
    return EvalResult(name=name, eval_type="contains_keywords", passed=passed, score=score, message=msg)


def _has_markdown_headers(output: str, name: str, params: dict) -> EvalResult:
    min_headers = int(params.get("min_headers", 1))
    headers = re.findall(r"^#{1,6} .+", output, re.MULTILINE)
    passed = len(headers) >= min_headers
    return EvalResult(
        name=name,
        eval_type="has_markdown_headers",
        passed=passed,
        score=1.0 if passed else len(headers) / max(min_headers, 1),
        message=f"Found {len(headers)} markdown headers (min {min_headers})",
    )


def _has_bullet_points(output: str, name: str, params: dict) -> EvalResult:
    min_bullets = int(params.get("min_bullets", 1))
    bullets = re.findall(r"^\s*[-*•] .+", output, re.MULTILINE)
    passed = len(bullets) >= min_bullets
    return EvalResult(
        name=name,
        eval_type="has_bullet_points",
        passed=passed,
        score=1.0 if passed else len(bullets) / max(min_bullets, 1),
        message=f"Found {len(bullets)} bullet points (min {min_bullets})",
    )


def _no_repetition(output: str, name: str, params: dict) -> EvalResult:  # noqa: ARG001
    lines = [ln.strip() for ln in output.splitlines() if ln.strip()]
    duplicates = len(lines) - len(set(lines))
    passed = duplicates == 0
    return EvalResult(
        name=name,
        eval_type="no_repetition",
        passed=passed,
        score=1.0 if passed else 0.5,
        message="No duplicate lines" if passed else f"{duplicates} duplicate lines found",
    )


def _json_has_keys(output: str, name: str, params: dict) -> EvalResult:
    """Check that every object in a JSON array contains required keys."""
    required_keys: list[str] = params.get("keys", [])
    try:
        data = json.loads(output.strip())
        items = data if isinstance(data, list) else [data]
        missing_per_item = []
        for i, item in enumerate(items):
            if isinstance(item, dict):
                m = [k for k in required_keys if k not in item]
                if m:
                    missing_per_item.append((i, m))
        passed = len(missing_per_item) == 0
        msg = (
            f"All {len(items)} objects have required keys"
            if passed
            else f"{len(missing_per_item)} objects missing keys: {missing_per_item[:3]}"
        )
        return EvalResult(name=name, eval_type="json_has_keys", passed=passed, score=1.0 if passed else 0.0, message=msg)
    except (json.JSONDecodeError, TypeError) as exc:
        return EvalResult(name=name, eval_type="json_has_keys", passed=False, score=0.0, message=f"Could not parse JSON: {exc}")


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

_EVAL_FN: dict[str, Callable[[str, str, dict], EvalResult]] = {
    "min_length": _min_length,
    "max_length": _max_length,
    "non_empty": _non_empty,
    "json_valid": _json_valid,
    "json_array": _json_array,
    "contains_keywords": _contains_keywords,
    "has_markdown_headers": _has_markdown_headers,
    "has_bullet_points": _has_bullet_points,
    "no_repetition": _no_repetition,
    "json_has_keys": _json_has_keys,
}


def run_eval(eval_type: str, output: str, name: str, params: dict) -> EvalResult:
    """Run a single evaluator by type name."""
    fn = _EVAL_FN.get(eval_type)
    if fn is None:
        return EvalResult(
            name=name,
            eval_type=eval_type,
            passed=False,
            score=0.0,
            message=f"Unknown eval type: '{eval_type}'. Available: {list(_EVAL_FN)}",
        )
    return fn(output, name, params)


def available_eval_types() -> list[str]:
    return sorted(_EVAL_FN.keys())
