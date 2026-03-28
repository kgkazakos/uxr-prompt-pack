"""CLI entry-point for uxr-prompt-pack."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import click
import yaml

from uxr_prompt_pack.evals import available_eval_types
from uxr_prompt_pack.models import PromptCard
from uxr_prompt_pack.registry import PromptRegistry, get_registry, load_card, reset_registry
from uxr_prompt_pack.runner import AVAILABLE_BACKENDS, eval_output, run_prompt

# ---------------------------------------------------------------------------
# Shared context helpers
# ---------------------------------------------------------------------------

def _registry(extra_dir: str | None) -> PromptRegistry:
    reset_registry()
    reg = get_registry(Path(extra_dir) if extra_dir else None)
    if len(reg) == 0:
        click.echo("⚠  No prompts found. Run from the repo root or use --prompts-dir.", err=True)
    return reg


def _colour_bool(b: bool) -> str:
    return click.style("✓ pass", fg="green") if b else click.style("✗ fail", fg="red")


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------

@click.group()
@click.version_option()
def cli() -> None:
    """uxr-prompt-pack — versioned LLM prompt library for UX research."""


# ---------------------------------------------------------------------------
# list
# ---------------------------------------------------------------------------

@cli.command("list")
@click.option("--category", "-c", default=None, help="Filter by category")
@click.option("--tag", "-t", default=None, help="Filter by tag")
@click.option("--audience", "-a", default=None, help="Filter by audience")
@click.option("--prompts-dir", default=None, help="Extra directory of user prompts")
@click.option("--json", "as_json", is_flag=True, default=False, help="Output as JSON")
def list_prompts(
    category: str | None,
    tag: str | None,
    audience: str | None,
    prompts_dir: str | None,
    as_json: bool,
) -> None:
    """List available prompts."""
    reg = _registry(prompts_dir)
    cards = reg.filter(category=category, tag=tag, audience=audience)

    if as_json:
        data = [
            {
                "name": c.name,
                "version": c.version,
                "category": c.category,
                "description": c.description,
                "tags": c.tags,
                "audience": c.audience,
                "variables": c.variables,
                "evals": len(c.evals),
            }
            for c in cards
        ]
        click.echo(json.dumps(data, indent=2))
        return

    if not cards:
        click.echo("No prompts match the given filters.")
        return

    # Group by category
    by_cat: dict[str, list[PromptCard]] = {}
    for c in cards:
        by_cat.setdefault(c.category, []).append(c)

    click.echo(f"\n{len(cards)} prompt(s) found\n")
    for cat, items in sorted(by_cat.items()):
        click.echo(click.style(f"  {cat}", bold=True, fg="cyan"))
        for c in items:
            evals_str = click.style(f"{len(c.evals)} evals", fg="yellow")
            click.echo(f"    {click.style(c.name, bold=True)}  v{c.version}  [{evals_str}]")
            click.echo(f"      {c.description}")
        click.echo()


# ---------------------------------------------------------------------------
# show
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@click.option("--prompts-dir", default=None)
def show(name: str, prompts_dir: str | None) -> None:
    """Show details for a single prompt."""
    reg = _registry(prompts_dir)
    try:
        card = reg.get(name)
    except KeyError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    click.echo(f"\n{click.style(card.name, bold=True, fg='cyan')}  v{card.version}")
    click.echo(f"Category : {card.category}")
    click.echo(f"Tags     : {', '.join(card.tags) or '—'}")
    click.echo(f"Audience : {', '.join(card.audience) or '—'}")
    click.echo(f"\n{card.description}\n")

    if card.variables:
        click.echo(click.style("Variables:", bold=True))
        for v in card.variables:
            click.echo(f"  {{{v}}}")
        click.echo()

    click.echo(click.style("Template:", bold=True))
    click.echo("  " + "\n  ".join(card.template.splitlines()))
    click.echo()

    if card.evals:
        click.echo(click.style("Evals:", bold=True))
        for e in card.evals:
            params_str = f"  {e.params}" if e.params else ""
            click.echo(f"  [{e.type}] {e.name}{params_str}")
        click.echo()

    if card.model_hints:
        click.echo(click.style("Model hints:", bold=True))
        for k, v in card.model_hints.items():
            click.echo(f"  {k}: {v}")
        click.echo()

    if card.changelog:
        click.echo(click.style("Changelog:", bold=True))
        for entry in card.changelog:
            click.echo(f"  {entry.get('version', '?')}  {entry.get('date', '')}  {entry.get('notes', '')}")


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@click.option("--var", "-v", "vars_raw", multiple=True, metavar="KEY=VALUE", help="Template variable (repeatable)")
@click.option("--vars-file", default=None, type=click.Path(exists=True), help="JSON file with variables dict")
@click.option("--backend", "-b", default=None, type=click.Choice(AVAILABLE_BACKENDS + ["none"]), help="LLM backend")
@click.option("--model", default="", help="Override model name")
@click.option("--output-file", "-o", default=None, type=click.Path(), help="Write output to file")
@click.option("--show-template", is_flag=True, default=False, help="Print the filled template")
@click.option("--prompts-dir", default=None)
def run(
    name: str,
    vars_raw: tuple[str, ...],
    vars_file: str | None,
    backend: str | None,
    model: str,
    output_file: str | None,
    show_template: bool,
    prompts_dir: str | None,
) -> None:
    """Run a prompt, optionally calling an LLM backend."""
    reg = _registry(prompts_dir)
    try:
        card = reg.get(name)
    except KeyError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    # Collect variables
    variables: dict[str, str] = {}
    if vars_file:
        with open(vars_file) as fh:
            variables.update(json.load(fh))
    for item in vars_raw:
        if "=" not in item:
            click.echo(f"Invalid --var format '{item}' — expected KEY=VALUE", err=True)
            sys.exit(1)
        k, v = item.split("=", 1)
        variables[k] = v

    # Fill template
    try:
        filled = card.fill(**variables)
    except ValueError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    if show_template:
        click.echo(click.style("--- Filled template ---", fg="yellow"))
        click.echo(filled)
        click.echo(click.style("-----------------------", fg="yellow"))

    effective_backend = None if (backend is None or backend == "none") else backend

    result = run_prompt(card, variables, backend=effective_backend, model=model)

    if result.output is not None:
        click.echo(result.output)
        if output_file:
            Path(output_file).write_text(result.output, encoding="utf-8")
            click.echo(click.style(f"\nOutput written to {output_file}", fg="cyan"), err=True)

        if result.eval_results:
            click.echo(click.style("\n--- Eval results ---", fg="yellow"), err=True)
            for r in result.eval_results:
                click.echo(f"  {_colour_bool(r.passed)}  {r.name} — {r.message}", err=True)
            summary_colour = "green" if result.passed else "red"
            click.echo(click.style(f"\n  {result.eval_summary}", fg=summary_colour, bold=True), err=True)
    else:
        click.echo(click.style("Template filled. No backend specified — use --backend to call an LLM.", fg="yellow"), err=True)
        click.echo(filled)


# ---------------------------------------------------------------------------
# eval
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@click.argument("output_file", type=click.Path(exists=True))
@click.option("--prompts-dir", default=None)
@click.option("--json", "as_json", is_flag=True, default=False)
def eval_cmd(name: str, output_file: str, prompts_dir: str | None, as_json: bool) -> None:
    """Evaluate a saved LLM output against a prompt's eval suite."""
    reg = _registry(prompts_dir)
    try:
        card = reg.get(name)
    except KeyError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    output_text = Path(output_file).read_text(encoding="utf-8")
    results = eval_output(card, output_text)

    if as_json:
        data = [
            {"name": r.name, "type": r.eval_type, "passed": r.passed, "score": r.score, "message": r.message}
            for r in results
        ]
        click.echo(json.dumps(data, indent=2))
        return

    click.echo(f"\nEvals for '{name}' against {output_file}\n")
    for r in results:
        click.echo(f"  {_colour_bool(r.passed)}  [{r.eval_type}] {r.name}")
        click.echo(f"       {r.message}")

    total = len(results)
    passed = sum(1 for r in results if r.passed)
    colour = "green" if passed == total else "red"
    click.echo(click.style(f"\n  {passed}/{total} evals passed", fg=colour, bold=True))
    sys.exit(0 if passed == total else 1)


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("yaml_file", type=click.Path(exists=True))
def validate(yaml_file: str) -> None:
    """Validate a prompt YAML file before adding it to the library."""
    try:
        card = load_card(Path(yaml_file))
    except Exception as exc:
        click.echo(click.style(f"✗  Parse error: {exc}", fg="red"))
        sys.exit(1)

    errors: list[str] = []
    if not card.name:
        errors.append("'name' is required")
    if not card.template:
        errors.append("'template' is required")

    # Check variable placeholders match declared list
    import re
    found_vars = set(re.findall(r"\{(\w+)\}", card.template))
    declared = set(card.variables)
    undeclared = found_vars - declared
    unused = declared - found_vars
    if undeclared:
        errors.append(f"Template uses undeclared variables: {undeclared}")
    if unused:
        errors.append(f"Declared variables not in template: {unused}")

    # Check eval types
    known = set(available_eval_types())
    for e in card.evals:
        if e.type not in known:
            errors.append(f"Unknown eval type '{e.type}' in eval '{e.name}'")

    if errors:
        for err in errors:
            click.echo(click.style(f"  ✗  {err}", fg="red"))
        sys.exit(1)
    else:
        click.echo(click.style(f"  ✓  {card.name} v{card.version} is valid ({len(card.evals)} evals, {len(card.variables)} variables)", fg="green"))


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@click.option("--format", "-f", "fmt", type=click.Choice(["yaml", "json", "md"]), default="yaml")
@click.option("--prompts-dir", default=None)
def export(name: str, fmt: str, prompts_dir: str | None) -> None:
    """Export a prompt to YAML, JSON, or Markdown."""
    reg = _registry(prompts_dir)
    try:
        card = reg.get(name)
    except KeyError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    if fmt == "yaml":
        data = {
            "name": card.name,
            "version": card.version,
            "description": card.description,
            "category": card.category,
            "template": card.template,
            "variables": card.variables,
            "tags": card.tags,
            "audience": card.audience,
            "model_hints": card.model_hints,
            "evals": [{"type": e.type, "name": e.name, "params": e.params} for e in card.evals],
            "changelog": card.changelog,
        }
        click.echo(yaml.dump(data, allow_unicode=True, sort_keys=False))

    elif fmt == "json":
        data = {
            "name": card.name,
            "version": card.version,
            "description": card.description,
            "category": card.category,
            "template": card.template,
            "variables": card.variables,
            "tags": card.tags,
            "audience": card.audience,
            "model_hints": card.model_hints,
            "evals": [{"type": e.type, "name": e.name, "params": e.params} for e in card.evals],
            "changelog": card.changelog,
        }
        click.echo(json.dumps(data, indent=2))

    elif fmt == "md":
        lines = [
            f"# {card.name}  (v{card.version})\n",
            f"> {card.description}\n",
            f"**Category:** {card.category}  |  **Tags:** {', '.join(card.tags)}  |  **Audience:** {', '.join(card.audience)}\n",
            "## Template\n",
            "```",
            card.template,
            "```\n",
        ]
        if card.variables:
            lines += ["## Variables\n"] + [f"- `{{{v}}}`" for v in card.variables] + ["\n"]
        if card.evals:
            lines += ["## Evals\n"] + [f"- **[{e.type}]** {e.name}" + (f" `{e.params}`" if e.params else "") for e in card.evals] + ["\n"]
        if card.changelog:
            lines += ["## Changelog\n"] + [f"- **{e.get('version')}** ({e.get('date')}) — {e.get('notes')}" for e in card.changelog]
        click.echo("\n".join(lines))


# ---------------------------------------------------------------------------
# evals (list eval types)
# ---------------------------------------------------------------------------

@cli.command("evals")
def list_evals() -> None:
    """List all built-in eval types."""
    click.echo("\nBuilt-in eval types:\n")
    descriptions = {
        "min_length": "Output must have at least N characters  (param: chars)",
        "max_length": "Output must have at most N characters   (param: chars)",
        "non_empty": "Output must not be blank",
        "json_valid": "Output must be parseable JSON",
        "json_array": "Output must be a JSON array with ≥ N items  (param: min_items)",
        "json_has_keys": "Every object in a JSON array must have specified keys  (param: keys)",
        "contains_keywords": "Output must contain all listed keywords  (param: keywords)",
        "has_markdown_headers": "Output must contain ≥ N markdown headers  (param: min_headers)",
        "has_bullet_points": "Output must contain ≥ N bullet points  (param: min_bullets)",
        "no_repetition": "Output must not have duplicate lines",
    }
    for t in available_eval_types():
        click.echo(f"  {click.style(t, fg='cyan', bold=True)}")
        if t in descriptions:
            click.echo(f"    {descriptions[t]}")
    click.echo()


# Keep the old name registered for backward compat
cli.add_command(eval_cmd, name="eval")
