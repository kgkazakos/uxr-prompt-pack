"""Tests for uxr_prompt_pack.cli via Click's test runner."""
import json

import pytest
import yaml
from click.testing import CliRunner

from uxr_prompt_pack.cli import cli
from uxr_prompt_pack.registry import reset_registry


@pytest.fixture(autouse=True)
def _reset():
    reset_registry()
    yield
    reset_registry()


@pytest.fixture()
def runner():
    return CliRunner()


@pytest.fixture()
def user_prompts_dir(tmp_path):
    card = {
        "name": "cli-test-prompt",
        "version": "1.0.0",
        "description": "CLI test prompt",
        "category": "test",
        "template": "Subject: {subject}. Task: {task}.",
        "variables": ["subject", "task"],
        "tags": ["test"],
        "audience": ["practitioners"],
        "evals": [
            {"type": "non_empty", "name": "not empty"},
            {"type": "contains_keywords", "name": "has subject", "params": {"keywords": ["Subject"]}},
        ],
    }
    (tmp_path / "cli-test-prompt.yaml").write_text(yaml.dump(card))
    return str(tmp_path)


# ---------------------------------------------------------------------------
# list
# ---------------------------------------------------------------------------

def test_list_default(runner):
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "thematic-coder" in result.output


def test_list_json(runner):
    result = runner.invoke(cli, ["list", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert isinstance(data, list)
    assert any(d["name"] == "thematic-coder" for d in data)


def test_list_filter_category(runner):
    result = runner.invoke(cli, ["list", "--category", "analysis"])
    assert result.exit_code == 0
    assert "thematic-coder" in result.output


def test_list_extra_prompts_dir(runner, user_prompts_dir):
    result = runner.invoke(cli, ["list", "--prompts-dir", user_prompts_dir])
    assert result.exit_code == 0
    assert "cli-test-prompt" in result.output


# ---------------------------------------------------------------------------
# show
# ---------------------------------------------------------------------------

def test_show_existing(runner):
    result = runner.invoke(cli, ["show", "thematic-coder"])
    assert result.exit_code == 0
    assert "thematic-coder" in result.output
    assert "research_focus" in result.output


def test_show_missing(runner):
    result = runner.invoke(cli, ["show", "nonexistent-prompt"])
    assert result.exit_code == 1


# ---------------------------------------------------------------------------
# run  (template-only, no backend)
# ---------------------------------------------------------------------------

def test_run_template_only(runner, user_prompts_dir):
    result = runner.invoke(cli, [
        "run", "cli-test-prompt",
        "--var", "subject=navigation",
        "--var", "task=find the settings page",
        "--prompts-dir", user_prompts_dir,
    ])
    assert result.exit_code == 0
    assert "Subject: navigation" in result.output


def test_run_missing_variable(runner, user_prompts_dir):
    result = runner.invoke(cli, [
        "run", "cli-test-prompt",
        "--var", "subject=navigation",
        "--prompts-dir", user_prompts_dir,
    ])
    assert result.exit_code == 1


def test_run_vars_file(runner, user_prompts_dir, tmp_path):
    vars_file = tmp_path / "vars.json"
    vars_file.write_text(json.dumps({"subject": "checkout", "task": "complete purchase"}))
    result = runner.invoke(cli, [
        "run", "cli-test-prompt",
        "--vars-file", str(vars_file),
        "--prompts-dir", user_prompts_dir,
    ])
    assert result.exit_code == 0
    assert "checkout" in result.output


def test_run_show_template(runner, user_prompts_dir):
    result = runner.invoke(cli, [
        "run", "cli-test-prompt",
        "--var", "subject=S",
        "--var", "task=T",
        "--show-template",
        "--prompts-dir", user_prompts_dir,
    ])
    assert result.exit_code == 0
    assert "Filled template" in result.output


def test_run_eval_on_output(runner, user_prompts_dir, tmp_path):
    # Write a pre-existing output file and run eval against it
    output_file = tmp_path / "output.txt"
    output_file.write_text("Subject: navigation is here.")
    result = runner.invoke(cli, [
        "eval", "cli-test-prompt",
        str(output_file),
        "--prompts-dir", user_prompts_dir,
    ])
    assert result.exit_code == 0
    assert "pass" in result.output.lower()


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------

def test_validate_valid(runner, tmp_path):
    card = {
        "name": "valid-card",
        "version": "1.0.0",
        "description": "desc",
        "category": "test",
        "template": "Input: {input}",
        "variables": ["input"],
        "tags": [],
        "audience": [],
        "evals": [{"type": "non_empty", "name": "ne"}],
    }
    p = tmp_path / "valid.yaml"
    p.write_text(yaml.dump(card))
    result = runner.invoke(cli, ["validate", str(p)])
    assert result.exit_code == 0
    assert "valid" in result.output.lower()


def test_validate_missing_template(runner, tmp_path):
    card = {"name": "broken", "variables": []}
    p = tmp_path / "broken.yaml"
    p.write_text(yaml.dump(card))
    result = runner.invoke(cli, ["validate", str(p)])
    assert result.exit_code == 1


def test_validate_undeclared_variable(runner, tmp_path):
    card = {
        "name": "bad-vars",
        "version": "1.0.0",
        "template": "Hello {name} and {undeclared}.",
        "variables": ["name"],
        "evals": [],
    }
    p = tmp_path / "badvars.yaml"
    p.write_text(yaml.dump(card))
    result = runner.invoke(cli, ["validate", str(p)])
    assert result.exit_code == 1
    assert "undeclared" in result.output.lower()


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

def test_export_yaml(runner):
    result = runner.invoke(cli, ["export", "thematic-coder", "--format", "yaml"])
    assert result.exit_code == 0
    data = yaml.safe_load(result.output)
    assert data["name"] == "thematic-coder"


def test_export_json(runner):
    result = runner.invoke(cli, ["export", "thematic-coder", "--format", "json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["name"] == "thematic-coder"


def test_export_md(runner):
    result = runner.invoke(cli, ["export", "thematic-coder", "--format", "md"])
    assert result.exit_code == 0
    assert "# thematic-coder" in result.output


# ---------------------------------------------------------------------------
# evals (list eval types)
# ---------------------------------------------------------------------------

def test_list_evals_command(runner):
    result = runner.invoke(cli, ["evals"])
    assert result.exit_code == 0
    assert "min_length" in result.output
    assert "json_valid" in result.output
