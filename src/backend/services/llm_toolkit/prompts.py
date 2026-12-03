"""Prompt patterns as plain functions that return the prompt text.

Each one is a technique from docs/llm/PROMPTING.md, written for the hub's tasks
(ticket routing, incident summaries, cost explanations). Keeping prompts in code means
they are versioned, reviewed and testable like everything else.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Iterable, Sequence


def classify(text: str, labels: Sequence[str], examples: Iterable[tuple[str, str]] = ()) -> str:
    """Zero-shot, or few-shot when ``examples`` (text, label) are given. The answer is
    constrained to one label so it can be parsed."""
    if not labels:
        raise ValueError("need at least one label")
    shots = "".join(f"Text: {t}\nLabel: {label}\n\n" for t, label in examples)
    return (
        f"Classify the text into exactly one of these labels: {', '.join(labels)}.\n"
        "Reply with the label only.\n\n"
        f"{shots}Text: {text}\nLabel:"
    )


def parse_label(reply: str, labels: Sequence[str]) -> str | None:
    """The label a classification reply chose, or None if it isn't one of them."""
    cleaned = reply.strip().strip(".").casefold()
    return next((label for label in labels if label.casefold() == cleaned), None)


def step_by_step(question: str) -> str:
    """Chain-of-thought: reasoning first, then a marked final line that can be parsed."""
    return (
        f"{question}\n\n"
        "Think it through step by step. Then give the result on a last line that starts\n"
        "with 'Answer:'."
    )


def final_answer(reply: str) -> str | None:
    """The text after the last 'Answer:' line of a step-by-step reply."""
    lines = [line for line in reply.splitlines() if line.strip().lower().startswith("answer:")]
    return lines[-1].split(":", 1)[1].strip() if lines else None


def majority(answers: Iterable[str | None]) -> str | None:
    """Self-consistency: ask the same step-by-step prompt several times (temperature > 0)
    and keep the most common final answer. Ties go to the answer seen first."""
    counts = Counter(a for a in answers if a)
    return counts.most_common(1)[0][0] if counts else None


def json_output(task: str, schema: dict[str, str]) -> str:
    """Ask for JSON with named fields. Prefer the API's structured-output mode when the
    provider has one; this is the portable fallback."""
    fields = json.dumps({k: f"<{v}>" for k, v in schema.items()}, indent=2)
    return f"{task}\n\nReply with JSON only, no prose or code fences, in this shape:\n{fields}"


def role(role_description: str, task: str, constraints: Sequence[str] = ()) -> str:
    """A role plus explicit constraints; the constraints do most of the work."""
    rules = "".join(f"- {c}\n" for c in constraints)
    return f"You are {role_description}.\n\n{task}\n" + (f"\nConstraints:\n{rules}" if rules else "")


def summarize_incident(timeline: str, max_bullets: int = 5) -> str:
    """Grounded summary for a post-incident review."""
    return role(
        "an SRE writing a post-incident summary",
        f"Summarise this incident timeline in at most {max_bullets} bullets: impact, cause, fix, follow-ups.\n\n"
        f"Timeline:\n{timeline}",
        [
            "Use only facts from the timeline; write 'unknown' for anything it doesn't say.",
            "Keep timestamps and service names exactly as written.",
        ],
    )


def critique(task: str, draft: str) -> str:
    """Self-critique: a second pass that checks a draft against the task and fixes it."""
    return (
        f"Task:\n{task}\n\nDraft:\n{draft}\n\n"
        "List any errors, unsupported claims or missing points in the draft, then write a corrected\n"
        "version after a line that says 'Revised:'."
    )


if __name__ == "__main__":
    labels = ["billing", "outage", "access-request"]
    print(classify("I can't log into the staging cluster", labels, [("Invoice is wrong", "billing")]))
    print(parse_label(" Access-Request. ", labels))
    print(majority([final_answer("...\nAnswer: 42"), final_answer("Answer: 41"), final_answer("x\nAnswer: 42")]))
