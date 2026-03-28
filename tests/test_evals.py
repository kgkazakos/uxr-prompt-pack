"""Tests for uxr_prompt_pack.evals."""
import json

from uxr_prompt_pack.evals import available_eval_types, run_eval

# ---------------------------------------------------------------------------
# min_length / max_length / non_empty
# ---------------------------------------------------------------------------

def test_min_length_pass():
    r = run_eval("min_length", "hello world", "test", {"chars": 5})
    assert r.passed is True
    assert r.score == 1.0


def test_min_length_fail():
    r = run_eval("min_length", "hi", "test", {"chars": 10})
    assert r.passed is False
    assert r.score == 0.0


def test_max_length_pass():
    r = run_eval("max_length", "short", "test", {"chars": 100})
    assert r.passed is True


def test_max_length_fail():
    r = run_eval("max_length", "x" * 200, "test", {"chars": 50})
    assert r.passed is False


def test_non_empty_pass():
    r = run_eval("non_empty", "some text", "test", {})
    assert r.passed is True


def test_non_empty_fail():
    r = run_eval("non_empty", "   ", "test", {})
    assert r.passed is False


# ---------------------------------------------------------------------------
# JSON evaluators
# ---------------------------------------------------------------------------

def test_json_valid_pass():
    r = run_eval("json_valid", '[{"key": "val"}]', "test", {})
    assert r.passed is True


def test_json_valid_fail():
    r = run_eval("json_valid", "not json", "test", {})
    assert r.passed is False
    assert "Invalid JSON" in r.message


def test_json_array_pass():
    data = json.dumps([{"a": 1}, {"a": 2}])
    r = run_eval("json_array", data, "test", {"min_items": 2})
    assert r.passed is True


def test_json_array_fail_count():
    data = json.dumps([{"a": 1}])
    r = run_eval("json_array", data, "test", {"min_items": 3})
    assert r.passed is False
    assert r.score < 1.0


def test_json_array_not_array():
    data = json.dumps({"a": 1})
    r = run_eval("json_array", data, "test", {"min_items": 1})
    assert r.passed is False
    assert "not a JSON array" in r.message


def test_json_has_keys_pass():
    data = json.dumps([{"name": "x", "value": 1}, {"name": "y", "value": 2}])
    r = run_eval("json_has_keys", data, "test", {"keys": ["name", "value"]})
    assert r.passed is True


def test_json_has_keys_fail():
    data = json.dumps([{"name": "x"}, {"name": "y"}])
    r = run_eval("json_has_keys", data, "test", {"keys": ["name", "value"]})
    assert r.passed is False
    assert "missing keys" in r.message.lower()


def test_json_has_keys_single_object():
    data = json.dumps({"a": 1, "b": 2})
    r = run_eval("json_has_keys", data, "test", {"keys": ["a", "b"]})
    assert r.passed is True


# ---------------------------------------------------------------------------
# Text evaluators
# ---------------------------------------------------------------------------

def test_contains_keywords_pass():
    r = run_eval("contains_keywords", "The Evidence shows high Confidence here.", "test", {"keywords": ["evidence", "confidence"]})
    assert r.passed is True
    assert r.score == 1.0


def test_contains_keywords_partial():
    r = run_eval("contains_keywords", "Only evidence mentioned.", "test", {"keywords": ["evidence", "confidence"]})
    assert r.passed is False
    assert r.score == 0.5


def test_contains_keywords_empty_list():
    r = run_eval("contains_keywords", "anything", "test", {"keywords": []})
    assert r.passed is True


def test_has_markdown_headers_pass():
    text = "## Section One\n\nSome text.\n\n## Section Two\n\nMore text."
    r = run_eval("has_markdown_headers", text, "test", {"min_headers": 2})
    assert r.passed is True


def test_has_markdown_headers_fail():
    r = run_eval("has_markdown_headers", "No headers here.", "test", {"min_headers": 1})
    assert r.passed is False


def test_has_bullet_points_pass():
    text = "- First\n- Second\n- Third"
    r = run_eval("has_bullet_points", text, "test", {"min_bullets": 3})
    assert r.passed is True


def test_has_bullet_points_fail():
    r = run_eval("has_bullet_points", "No bullets.", "test", {"min_bullets": 2})
    assert r.passed is False


def test_no_repetition_pass():
    text = "line one\nline two\nline three"
    r = run_eval("no_repetition", text, "test", {})
    assert r.passed is True


def test_no_repetition_fail():
    text = "duplicate line\nduplicate line\nother line"
    r = run_eval("no_repetition", text, "test", {})
    assert r.passed is False


# ---------------------------------------------------------------------------
# Unknown eval type
# ---------------------------------------------------------------------------

def test_unknown_eval_type():
    r = run_eval("nonexistent_type", "some output", "test", {})
    assert r.passed is False
    assert "Unknown eval type" in r.message


# ---------------------------------------------------------------------------
# available_eval_types
# ---------------------------------------------------------------------------

def test_available_eval_types_returns_list():
    types = available_eval_types()
    assert isinstance(types, list)
    assert "min_length" in types
    assert "json_valid" in types
    assert "contains_keywords" in types
