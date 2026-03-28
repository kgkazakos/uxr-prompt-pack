"""Tests for uxr_prompt_pack.runner — no LLM calls required."""
from pathlib import Path

import pytest

from uxr_prompt_pack.models import EvalSpec, PromptCard
from uxr_prompt_pack.registry import get_registry, reset_registry
from uxr_prompt_pack.runner import eval_output, run_prompt

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _card_with_evals() -> PromptCard:
    return PromptCard(
        name="runner-test",
        version="1.0.0",
        description="Runner test card",
        category="test",
        template="Analyse: {input_text}",
        variables=["input_text"],
        tags=[],
        audience=[],
        evals=[
            EvalSpec(type="non_empty", name="not empty"),
            EvalSpec(type="min_length", name="at least 10 chars", params={"chars": 10}),
            EvalSpec(type="contains_keywords", name="has keyword", params={"keywords": ["found"]}),
        ],
    )


# ---------------------------------------------------------------------------
# run_prompt — no backend, output_text supplied
# ---------------------------------------------------------------------------

def test_run_prompt_with_output_text():
    card = _card_with_evals()
    result = run_prompt(card, {"input_text": "test input"}, output_text="Something found here indeed.")
    assert result.prompt_name == "runner-test"
    assert result.output == "Something found here indeed."
    assert len(result.eval_results) == 3
    assert result.passed is True


def test_run_prompt_output_fails_eval():
    card = _card_with_evals()
    result = run_prompt(card, {"input_text": "x"}, output_text="short")
    # "short" has no keyword "found"
    assert result.passed is False


def test_run_prompt_no_backend_no_output():
    card = _card_with_evals()
    result = run_prompt(card, {"input_text": "test input"})
    # No LLM, no output_text → output is None, no evals run
    assert result.output is None
    assert result.eval_results == []
    assert "Analyse: test input" in result.filled_template


def test_run_prompt_bad_backend():
    card = _card_with_evals()
    with pytest.raises(ValueError, match="Unknown backend"):
        run_prompt(card, {"input_text": "x"}, backend="nonexistent")


def test_run_prompt_missing_variable():
    card = _card_with_evals()
    with pytest.raises(ValueError, match="Missing variables"):
        run_prompt(card, {})


# ---------------------------------------------------------------------------
# eval_output
# ---------------------------------------------------------------------------

def test_eval_output_all_pass():
    card = _card_with_evals()
    output = "Something found here, definitely long enough."
    results = eval_output(card, output)
    assert len(results) == 3
    assert all(r.passed for r in results)


def test_eval_output_some_fail():
    card = _card_with_evals()
    results = eval_output(card, "x")
    [r for r in results if r.passed]
    failed = [r for r in results if not r.passed]
    assert len(failed) >= 1


def test_eval_output_returns_correct_eval_types():
    card = _card_with_evals()
    results = eval_output(card, "Found something here, long enough.")
    types = {r.eval_type for r in results}
    assert "non_empty" in types
    assert "min_length" in types
    assert "contains_keywords" in types


# ---------------------------------------------------------------------------
# Integration: run_prompt on bundled thematic-coder card
# ---------------------------------------------------------------------------

def test_bundled_thematic_coder_eval_against_fixture():
    reset_registry()
    reg = get_registry()
    card = reg.get("thematic-coder")

    fixture = Path(__file__).parent / "fixtures" / "sample_output.json"
    output_text = fixture.read_text(encoding="utf-8")

    results = eval_output(card, output_text)
    # All bundled evals should pass against the valid fixture
    for r in results:
        assert r.passed, f"Eval '{r.name}' failed: {r.message}"


def test_bundled_pain_point_extractor_fill():
    reset_registry()
    reg = get_registry()
    card = reg.get("pain-point-extractor")
    filled = card.fill(
        context="Mobile banking app",
        research_data="The login screen is confusing. I can never find the transfer button.",
    )
    assert "Mobile banking app" in filled
    assert "login screen" in filled


def test_bundled_executive_summary_writer_evals_on_good_output():
    reset_registry()
    reg = get_registry()
    card = reg.get("executive-summary-writer")

    good_output = """## What we studied
We studied how users manage tasks in mobile apps using diary studies with 12 participants.

## Who we talked to
12 knowledge workers aged 25–45, recruited via screener, remote diary study over 2 weeks.

## What we found
- Users switch between 3+ apps per task
- Notifications are the primary interruption driver
- Mental load peaks on Monday mornings

## What this means for decisions
Leadership needs to decide whether to prioritise consolidation or deep integration.
The onboarding flow requires a redesign based on observed first-session drop-off.

## Risks if we don't act
Without action, churn among power users will continue to increase quarter on quarter.

## Recommended next steps
- Prioritise notification management in Q3
- Run a follow-up diary study on Monday workflows
- Present findings to engineering leads by end of month
"""
    results = eval_output(card, good_output)
    for r in results:
        assert r.passed, f"Eval '{r.name}' failed: {r.message}"
