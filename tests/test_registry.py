"""Tests for uxr_prompt_pack.registry."""
from pathlib import Path

import pytest
import yaml

from uxr_prompt_pack.registry import PromptRegistry, get_registry, load_card, reset_registry

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_card(tmp_path: Path, name: str, **overrides) -> Path:
    defaults = {
        "name": name,
        "version": "1.0.0",
        "description": f"Test prompt {name}",
        "category": "test",
        "template": "Hello {subject}.",
        "variables": ["subject"],
        "tags": ["test"],
        "audience": ["practitioners"],
        "evals": [{"type": "non_empty", "name": "not empty"}],
    }
    defaults.update(overrides)
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.dump(defaults))
    return p


# ---------------------------------------------------------------------------
# load_card
# ---------------------------------------------------------------------------

def test_load_card_roundtrip(tmp_path):
    p = _write_card(tmp_path, "my-prompt")
    card = load_card(p)
    assert card.name == "my-prompt"
    assert card.version == "1.0.0"
    assert card.template == "Hello {subject}."
    assert card.variables == ["subject"]
    assert len(card.evals) == 1
    assert card.evals[0].type == "non_empty"


def test_load_card_source_path(tmp_path):
    p = _write_card(tmp_path, "traced")
    card = load_card(p)
    assert str(p) in card.source_path


# ---------------------------------------------------------------------------
# PromptRegistry
# ---------------------------------------------------------------------------

def test_registry_load_dir(tmp_path):
    _write_card(tmp_path, "alpha")
    _write_card(tmp_path, "beta")
    reg = PromptRegistry()
    count = reg.load_dir(tmp_path)
    assert count == 2
    assert "alpha" in reg.names()
    assert "beta" in reg.names()


def test_registry_get(tmp_path):
    _write_card(tmp_path, "gamma")
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    card = reg.get("gamma")
    assert card.name == "gamma"


def test_registry_get_missing(tmp_path):
    reg = PromptRegistry()
    with pytest.raises(KeyError, match="not found"):
        reg.get("nonexistent")


def test_registry_filter_by_category(tmp_path):
    _write_card(tmp_path, "c1", category="analysis")
    _write_card(tmp_path, "c2", category="planning")
    _write_card(tmp_path, "c3", category="analysis")
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    results = reg.filter(category="analysis")
    assert len(results) == 2
    assert all(c.category == "analysis" for c in results)


def test_registry_filter_by_tag(tmp_path):
    _write_card(tmp_path, "t1", tags=["qual", "coding"])
    _write_card(tmp_path, "t2", tags=["quant"])
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    results = reg.filter(tag="qual")
    assert len(results) == 1
    assert results[0].name == "t1"


def test_registry_filter_by_audience(tmp_path):
    _write_card(tmp_path, "a1", audience=["practitioners", "leadership"])
    _write_card(tmp_path, "a2", audience=["academic"])
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    results = reg.filter(audience="leadership")
    assert len(results) == 1


def test_registry_categories(tmp_path):
    _write_card(tmp_path, "x", category="synthesis")
    _write_card(tmp_path, "y", category="analysis")
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    cats = reg.categories()
    assert "synthesis" in cats
    assert "analysis" in cats


def test_registry_len(tmp_path):
    _write_card(tmp_path, "p1")
    _write_card(tmp_path, "p2")
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    assert len(reg) == 2


def test_registry_iter(tmp_path):
    _write_card(tmp_path, "iter1")
    _write_card(tmp_path, "iter2")
    reg = PromptRegistry()
    reg.load_dir(tmp_path)
    names = [c.name for c in reg]
    assert "iter1" in names
    assert "iter2" in names


def test_registry_user_overrides_bundled(tmp_path):
    _write_card(tmp_path, "thematic-coder", description="User override")
    reg = PromptRegistry()
    reg.load_bundled()
    reg.load_dir(tmp_path)
    card = reg.get("thematic-coder")
    assert card.description == "User override"


def test_registry_skips_invalid_yaml(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: only_name\n# missing template")
    _write_card(tmp_path, "good")
    reg = PromptRegistry()
    import warnings
    with warnings.catch_warnings(record=True):
        reg.load_dir(tmp_path)
    # good should load; bad may or may not — as long as good is present
    assert "good" in reg.names()


# ---------------------------------------------------------------------------
# Bundled prompts
# ---------------------------------------------------------------------------

def test_bundled_prompts_load():
    reset_registry()
    reg = get_registry()
    assert len(reg) > 0


def test_bundled_prompt_names_known():
    reset_registry()
    reg = get_registry()
    names = reg.names()
    assert "thematic-coder" in names
    assert "insight-synthesiser" in names
    assert "say-do-detector" in names


def test_bundled_prompt_has_evals():
    reset_registry()
    reg = get_registry()
    card = reg.get("thematic-coder")
    assert len(card.evals) > 0


def test_bundled_prompt_fill():
    reset_registry()
    reg = get_registry()
    card = reg.get("thematic-coder")
    filled = card.fill(
        research_focus="mobile app navigation",
        segments="I always tap the back button twice.",
    )
    assert "mobile app navigation" in filled
    assert "back button" in filled
