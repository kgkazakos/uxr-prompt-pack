"""Tests for uxr_prompt_pack.models."""
import pytest

from uxr_prompt_pack.models import EvalResult, PromptCard, PromptRun


def _make_card(**kwargs) -> PromptCard:
    defaults = dict(
        name="test-prompt",
        version="1.0.0",
        description="A test prompt",
        category="test",
        template="Hello {name}, your task is {task}.",
        variables=["name", "task"],
        tags=["test"],
        audience=["practitioners"],
        evals=[],
    )
    defaults.update(kwargs)
    return PromptCard(**defaults)


def test_fill_happy_path():
    card = _make_card()
    filled = card.fill(name="Alice", task="coding")
    assert filled == "Hello Alice, your task is coding."


def test_fill_missing_variable():
    card = _make_card()
    with pytest.raises(ValueError, match="Missing variables"):
        card.fill(name="Alice")


def test_fill_extra_variable_ignored():
    card = _make_card()
    # Extra variables should not cause errors — they're just ignored
    filled = card.fill(name="Alice", task="coding", extra="ignored")
    assert "Alice" in filled


def test_slug():
    card = _make_card(name="foo", version="2.1.0")
    assert card.slug == "foo@2.1.0"


def test_prompt_run_passed():
    results = [
        EvalResult(name="e1", eval_type="non_empty", passed=True, score=1.0, message="ok"),
        EvalResult(name="e2", eval_type="min_length", passed=True, score=1.0, message="ok"),
    ]
    run = PromptRun(
        prompt_name="p", prompt_version="1.0.0",
        filled_template="x", variables_used={},
        output="some output", eval_results=results,
    )
    assert run.passed is True
    assert "2/2" in run.eval_summary


def test_prompt_run_failed():
    results = [
        EvalResult(name="e1", eval_type="non_empty", passed=True, score=1.0, message="ok"),
        EvalResult(name="e2", eval_type="min_length", passed=False, score=0.0, message="too short"),
    ]
    run = PromptRun(
        prompt_name="p", prompt_version="1.0.0",
        filled_template="x", variables_used={},
        output="x", eval_results=results,
    )
    assert run.passed is False
    assert "1/2" in run.eval_summary
