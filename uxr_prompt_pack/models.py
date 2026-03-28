"""Core dataclasses for uxr-prompt-pack."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvalSpec:
    """A single evaluator definition inside a PromptCard."""

    type: str
    name: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptCard:
    """A versioned, self-describing prompt for a UX research task."""

    name: str
    version: str
    description: str
    category: str
    template: str
    variables: list[str]
    tags: list[str]
    audience: list[str]
    evals: list[EvalSpec]
    model_hints: dict[str, Any] = field(default_factory=dict)
    changelog: list[dict[str, str]] = field(default_factory=list)
    source_path: str = ""

    def fill(self, **kwargs: str) -> str:
        """Return the template with variables substituted."""
        missing = [v for v in self.variables if v not in kwargs]
        if missing:
            raise ValueError(f"Missing variables for prompt '{self.name}': {missing}")
        result = self.template
        for k, v in kwargs.items():
            result = result.replace("{" + k + "}", v)
        return result

    @property
    def slug(self) -> str:
        return f"{self.name}@{self.version}"


@dataclass
class EvalResult:
    """Result of a single evaluator applied to an output string."""

    name: str
    eval_type: str
    passed: bool
    score: float          # 0.0 – 1.0
    message: str


@dataclass
class PromptRun:
    """A complete prompt execution record."""

    prompt_name: str
    prompt_version: str
    filled_template: str
    variables_used: dict[str, str]
    output: str | None
    eval_results: list[EvalResult]

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.eval_results)

    @property
    def eval_summary(self) -> str:
        total = len(self.eval_results)
        ok = sum(1 for r in self.eval_results if r.passed)
        return f"{ok}/{total} evals passed"
