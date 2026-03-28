"""Prompt registry — discovers and loads PromptCard definitions from YAML."""
from __future__ import annotations

import importlib.resources
from pathlib import Path
from typing import Iterator

import yaml

from uxr_prompt_pack.models import EvalSpec, PromptCard

# ---------------------------------------------------------------------------
# YAML → PromptCard
# ---------------------------------------------------------------------------

def _card_from_dict(data: dict, source_path: str = "") -> PromptCard:
    raw_evals = data.get("evals", [])
    evals = [
        EvalSpec(
            type=e["type"],
            name=e.get("name", e["type"]),
            params=e.get("params", {}),
        )
        for e in raw_evals
    ]
    return PromptCard(
        name=data["name"],
        version=str(data.get("version", "1.0.0")),
        description=data.get("description", ""),
        category=data.get("category", "general"),
        template=data["template"],
        variables=data.get("variables", []),
        tags=data.get("tags", []),
        audience=data.get("audience", []),
        evals=evals,
        model_hints=data.get("model_hints", {}),
        changelog=data.get("changelog", []),
        source_path=source_path,
    )


def load_card(path: Path) -> PromptCard:
    """Load a single PromptCard from a YAML file."""
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return _card_from_dict(data, source_path=str(path))


# ---------------------------------------------------------------------------
# Default bundled prompts directory
# ---------------------------------------------------------------------------

def _bundled_prompts_dir() -> Path:
    """Return the path to the prompts/ directory shipped with the package."""
    # When installed as a package, look relative to this file's parent's parent
    candidate = Path(__file__).parent.parent / "prompts"
    if candidate.is_dir():
        return candidate
    # Fallback: importlib.resources style (works when installed as a wheel)
    try:
        ref = importlib.resources.files("uxr_prompt_pack").joinpath("../prompts")
        return Path(str(ref))
    except Exception:
        return candidate


# ---------------------------------------------------------------------------
# Registry class
# ---------------------------------------------------------------------------

class PromptRegistry:
    """In-memory collection of PromptCards.

    Loaded lazily from one or more directories. Custom user directories are
    merged on top of the bundled prompts — user prompts override same-named
    bundled ones.
    """

    def __init__(self) -> None:
        self._cards: dict[str, PromptCard] = {}

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_dir(self, directory: Path) -> int:
        """Scan *directory* for *.yaml / *.yml files and load each.

        Returns the number of cards loaded.
        """
        count = 0
        for p in sorted(directory.glob("*.yaml")) + sorted(directory.glob("*.yml")):
            try:
                card = load_card(p)
                self._cards[card.name] = card
                count += 1
            except Exception as exc:
                # Don't crash the whole registry — warn and continue
                import warnings
                warnings.warn(f"Skipping {p}: {exc}", stacklevel=2)
        return count

    def load_bundled(self) -> int:
        """Load the prompts shipped with this package."""
        d = _bundled_prompts_dir()
        if not d.is_dir():
            return 0
        return self.load_dir(d)

    def register(self, card: PromptCard) -> None:
        self._cards[card.name] = card

    # ------------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------------

    def get(self, name: str) -> PromptCard:
        if name not in self._cards:
            raise KeyError(f"Prompt '{name}' not found. Available: {self.names()}")
        return self._cards[name]

    def names(self) -> list[str]:
        return sorted(self._cards.keys())

    def all(self) -> list[PromptCard]:
        return [self._cards[n] for n in self.names()]

    def filter(
        self,
        *,
        category: str | None = None,
        tag: str | None = None,
        audience: str | None = None,
    ) -> list[PromptCard]:
        results = self.all()
        if category:
            results = [c for c in results if c.category == category]
        if tag:
            results = [c for c in results if tag in c.tags]
        if audience:
            results = [c for c in results if audience in c.audience]
        return results

    def categories(self) -> list[str]:
        return sorted({c.category for c in self.all()})

    def __len__(self) -> int:
        return len(self._cards)

    def __iter__(self) -> Iterator[PromptCard]:
        return iter(self.all())


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_default_registry: PromptRegistry | None = None


def get_registry(extra_dir: Path | None = None) -> PromptRegistry:
    """Return a PromptRegistry loaded with bundled + optional user prompts."""
    global _default_registry
    if _default_registry is None:
        _default_registry = PromptRegistry()
        _default_registry.load_bundled()
    if extra_dir and extra_dir.is_dir():
        _default_registry.load_dir(extra_dir)
    return _default_registry


def reset_registry() -> None:
    """Reset the module-level singleton (used in tests)."""
    global _default_registry
    _default_registry = None
