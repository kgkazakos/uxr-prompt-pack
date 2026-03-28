# uxr-prompt-pack

> Versioned LLM prompt library for UX research tasks — with built-in, model-agnostic output evals.

[![CI](https://github.com/kgkazakos/uxr-prompt-pack/actions/workflows/ci.yml/badge.svg)](https://github.com/kgkazakos/uxr-prompt-pack/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Most LLM prompt libraries treat prompts as static strings tucked in a constants file. This one treats them as first-class versioned artefacts — with declared variables, structured metadata, and an eval suite that tells you whether the output is actually fit for use.

## The problem it solves

UX research workflows increasingly involve LLMs, but prompt management is usually an afterthought: prompts scattered across notebooks, no version history, no way to know if an output is reliable before it goes into a report. `uxr-prompt-pack` fixes that.

## What's inside

**10 bundled prompt cards** covering the core UX research lifecycle:

| Card | Category | Method |
|------|----------|--------|
| `thematic-coder` | Analysis | Qual |
| `insight-synthesiser` | Synthesis | Qual |
| `interview-question-generator` | Planning | Qual |
| `pain-point-extractor` | Analysis | Qual |
| `jtbd-extractor` | Analysis | Qual |
| `say-do-detector` | Analysis | Qual |
| `affinity-clusterer` | Synthesis | Qual |
| `research-question-critiquer` | Planning | Qual |
| `participant-screener` | Planning | Qual |
| `executive-summary-writer` | Communication | Mixed |

**10 built-in eval types** — all rule-based, no API calls required:

```
min_length         max_length          non_empty
json_valid         json_array          json_has_keys
contains_keywords  has_markdown_headers  has_bullet_points
no_repetition
```

**Three optional LLM backends** — OpenAI, Anthropic, Gemini — all opt-in extras.

## Install

```bash
# Core (no LLM required)
pip install uxr-prompt-pack

# With a specific LLM backend
pip install "uxr-prompt-pack[anthropic]"
pip install "uxr-prompt-pack[openai]"
pip install "uxr-prompt-pack[gemini]"

# All backends
pip install "uxr-prompt-pack[all]"
```

## Quick start

### List prompts
```bash
uxr-prompt-pack list
uxr-prompt-pack list --category analysis
uxr-prompt-pack list --tag qualitative
```

### Inspect a prompt
```bash
uxr-prompt-pack show thematic-coder
```

### Fill a template (offline — no LLM)
```bash
uxr-prompt-pack run thematic-coder \
  --var research_focus="mobile checkout flow" \
  --var segments="I always tap the back button. The confirm button is invisible to me."
```

### Run with an LLM backend
```bash
export ANTHROPIC_API_KEY=...
uxr-prompt-pack run thematic-coder \
  --var research_focus="mobile checkout flow" \
  --var segments="I always tap the back button." \
  --backend anthropic \
  --output-file output.json
```

### Evaluate a saved output
```bash
uxr-prompt-pack eval thematic-coder output.json
```

### Validate your own prompt YAML
```bash
uxr-prompt-pack validate my-prompt.yaml
```

### Export a prompt to Markdown
```bash
uxr-prompt-pack export thematic-coder --format md
```

## Python API

```python
from uxr_prompt_pack import get_registry, eval_output, run_prompt

reg = get_registry()
card = reg.get("thematic-coder")

# Fill the template
filled = card.fill(
    research_focus="mobile checkout flow",
    segments="I always tap the back button twice.",
)

# Evaluate a pre-existing output (no LLM needed)
results = eval_output(card, your_llm_output)
for r in results:
    print(f"{'✓' if r.passed else '✗'} [{r.eval_type}] {r.name}: {r.message}")

# Or run the full pipeline with an LLM backend
result = run_prompt(
    card,
    variables={"research_focus": "...", "segments": "..."},
    backend="anthropic",
)
print(result.eval_summary)
```

## Bring your own prompts

Drop a YAML file in any directory and pass `--prompts-dir` to any command — or call `get_registry(extra_dir=Path("./my-prompts"))` in Python. User prompts override bundled ones of the same name.

```yaml
name: my-custom-coder
version: "1.0.0"
description: "Custom coding prompt for my domain"
category: analysis
template: |
  Analyse this data for {domain}: {data}
variables:
  - domain
  - data
tags:
  - custom
audience:
  - practitioners
evals:
  - type: non_empty
    name: "Output is not empty"
  - type: min_length
    name: "At least 50 chars"
    params:
      chars: 50
model_hints:
  temperature: 0.4
  max_tokens: 2000
```

## Prompt card schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ✓ | Unique slug |
| `version` | string | ✓ | Semantic version |
| `description` | string | ✓ | One-line description |
| `category` | string | ✓ | `analysis / synthesis / planning / communication` |
| `template` | string | ✓ | Prompt text with `{variable}` placeholders |
| `variables` | list | ✓ | Names of all template variables |
| `tags` | list | | Searchable tags |
| `audience` | list | | `practitioners / academic / leadership / ai-ml` |
| `evals` | list | | Eval specs — `type`, `name`, `params` |
| `model_hints` | dict | | `temperature`, `max_tokens`, `model` overrides |
| `changelog` | list | | Version history entries |

## Model-agnostic design

The core library (`pip install uxr-prompt-pack`) works entirely offline — template filling, eval execution, YAML loading — with zero API calls. LLM backends are optional extras. Swap `--backend openai` for `--backend anthropic` with no other changes. Bring your own client if you need streaming or custom configuration.

---

## Part of the CPR Ecosystem

`uxr-prompt-pack` is **Tool 2 of 40** in the [CPR Orbital series](https://github.com/kgkazakos) — a portfolio of open-source tools for AI-native product research, shipping every Friday from March to December 2026.

Related tools:
- **[transcript-cleaner](https://github.com/kgkazakos/transcript-cleaner)** — fixes diarization errors and messy turn-taking before you feed transcripts to these prompts
- **qual-sniffer** *(coming Apr 3)* — detects methodological weaknesses in discussion guides
- **research-rubric** *(coming Apr 24)* — evaluates qualitative research quality across saturation, bias, and evidence dimensions

Part of the broader [Computational Product Research (CPR)](https://github.com/kgkazakos) discipline — bridging rigorous research methods with modern AI tooling.

---

## License

MIT © 2026 Kostas Kazakos
