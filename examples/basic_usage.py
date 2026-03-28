"""Basic usage examples for uxr-prompt-pack.

Run this file directly:
    python examples/basic_usage.py

No LLM API key is required for these examples — they demonstrate
template filling and rule-based eval in offline mode.
"""
from __future__ import annotations

from uxr_prompt_pack import eval_output, get_registry
from uxr_prompt_pack.registry import reset_registry

# ---------------------------------------------------------------------------
# 1. Discover available prompts
# ---------------------------------------------------------------------------

reset_registry()
reg = get_registry()

print("=" * 60)
print(f"Loaded {len(reg)} prompts across {len(reg.categories())} categories")
print("Categories:", reg.categories())
print()

# ---------------------------------------------------------------------------
# 2. Fill a prompt template (no LLM needed)
# ---------------------------------------------------------------------------

card = reg.get("thematic-coder")
print(f"Prompt: {card.slug}")
print(f"Description: {card.description}")
print()

filled = card.fill(
    research_focus="onboarding experience in a mobile banking app",
    segments=(
        "I never know what step I'm on — it feels like it goes on forever.\n"
        "After I set up my account I wanted to add my credit card but I couldn't find it anywhere.\n"
        "The welcome email had a link but it didn't open in the app, it went to the browser which was weird."
    ),
)

print("--- Filled template (first 400 chars) ---")
print(filled[:400])
print("...")
print()

# ---------------------------------------------------------------------------
# 3. Evaluate a pre-existing output against the card's eval suite
# ---------------------------------------------------------------------------

sample_output = """[
  {
    "segment": "I never know what step I'm on",
    "code": "progress_visibility_failure",
    "theme": "Onboarding transparency",
    "rationale": "Participant cannot track their progress through a multi-step flow."
  },
  {
    "segment": "I couldn't find it anywhere",
    "code": "feature_discoverability_failure",
    "theme": "Information architecture",
    "rationale": "Post-onboarding feature location is unclear to the participant."
  }
]"""

print("--- Eval results for sample output ---")
results = eval_output(card, sample_output)
for r in results:
    status = "✓" if r.passed else "✗"
    print(f"  {status}  [{r.eval_type}] {r.name}: {r.message}")

all_passed = all(r.passed for r in results)
print()
print(f"All evals passed: {all_passed}")
print()

# ---------------------------------------------------------------------------
# 4. List prompts by category
# ---------------------------------------------------------------------------

print("--- Prompts by category ---")
for cat in reg.categories():
    cards = reg.filter(category=cat)
    print(f"  {cat}: {[c.name for c in cards]}")

print()

# ---------------------------------------------------------------------------
# 5. Use the insight-synthesiser card
# ---------------------------------------------------------------------------

synth_card = reg.get("insight-synthesiser")
synth_filled = synth_card.fill(
    research_question="How do knowledge workers manage task switching across tools?",
    observations=(
        "P1: I use 4 different apps just to track one project.\n"
        "P2: I lose context every time I switch to Slack.\n"
        "P3: Notifications pull me out of deep work at least 10 times a day.\n"
        "P4: I have a spreadsheet that duplicates half of what Jira does.\n"
        "P5: I can't remember where I left off when I come back after a meeting.\n"
        "P1: Monday mornings are chaos because everything piled up over the weekend.\n"
        "P6: I just keep everything in email because at least I know it's all in one place."
    ),
)

print("--- insight-synthesiser filled template (first 300 chars) ---")
print(synth_filled[:300])
print("...")
print()
print("Pass this to your LLM backend, then run eval_output() on the result.")
print()
print("Example: uxr-prompt-pack run insight-synthesiser \\")
print("           --var research_question='...' \\")
print("           --var observations='...' \\")
print("           --backend anthropic")
