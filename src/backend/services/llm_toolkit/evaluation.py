"""Evaluating LLM and RAG output: cheap string metrics, retrieval metrics, and an
LLM-as-judge with a strict output format.

Score retrieval and generation separately. Most bad RAG answers are retrieval misses,
and retrieval metrics need no model, so they run in CI on every change.
Standard library only; the judge model is an injected ``Callable[[str], str]``.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

# ---------------------------------------------------------------------------
# Answer metrics: compare an output with a reference answer.
# ---------------------------------------------------------------------------

_ARTICLES = re.compile(r"\b(a|an|the)\b")


def normalize(text: str) -> str:
    """Lower-case, drop punctuation (any Unicode punctuation, such as curly quotes and
    dashes) and articles, squeeze spaces (SQuAD-style)."""
    text = "".join(c for c in text.casefold() if not unicodedata.category(c).startswith("P"))
    return " ".join(_ARTICLES.sub(" ", text).split())


def exact_match(output: str, reference: str) -> float:
    return float(normalize(output) == normalize(reference))


def contains(output: str, reference: str) -> float:
    """1.0 when the normalised reference appears in the normalised output."""
    return float(normalize(reference) in normalize(output))


def token_f1(output: str, reference: str) -> float:
    """Harmonic mean of token precision and recall, counting repeats (SQuAD F1)."""
    out, ref = normalize(output).split(), normalize(reference).split()
    if not out or not ref:
        return float(out == ref)
    common = sum((Counter(out) & Counter(ref)).values())
    if common == 0:
        return 0.0
    precision, recall = common / len(out), common / len(ref)
    return 2 * precision * recall / (precision + recall)


# ---------------------------------------------------------------------------
# Retrieval metrics: ranked ids against the set of relevant ids.
# ---------------------------------------------------------------------------


def precision_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    """Relevant ids in the top k, divided by k (a short result list counts as misses)."""
    if k <= 0:
        raise ValueError("k must be positive")
    rel = set(relevant)
    return sum(r in rel for r in ranked[:k]) / k


def recall_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


def hit_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    return float(bool(set(relevant) & set(ranked[:k])))


def reciprocal_rank(ranked: Sequence[str], relevant: Iterable[str]) -> float:
    """1 / position of the first relevant id (0 when none is retrieved); its mean is MRR.
    Pass ``ranked[:k]`` for MRR@k."""
    rel = set(relevant)
    return next((1.0 / i for i, r in enumerate(ranked, 1) if r in rel), 0.0)


@dataclass
class Case:
    """One labelled question: which documents answer it and, optionally, the answer."""

    question: str
    relevant: list[str]
    reference: str | None = None


@dataclass
class Report:
    k: int
    hit_rate: float
    mrr: float
    recall: float
    misses: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return f"hit@{self.k} {self.hit_rate:.2f}  MRR@{self.k} {self.mrr:.2f}  recall@{self.k} {self.recall:.2f}" + (
            f"  misses: {self.misses}" if self.misses else ""
        )


def evaluate_retrieval(search: Callable[[str], Sequence[str]], cases: Sequence[Case], k: int = 4) -> Report:
    """Run ``search(question) -> ranked document ids`` over the cases.

    Distinct ids are kept in rank order, so several chunks of one document count once.
    Every metric looks at the top k only, MRR included (MRR@k).
    """
    if not cases:
        raise ValueError("no cases to evaluate")
    unlabelled = [c.question for c in cases if not c.relevant]
    if unlabelled:
        raise ValueError(f"cases without relevant documents can't be scored: {unlabelled}")
    hits = rr = rec = 0.0
    misses = []
    for case in cases:
        ranked = list(dict.fromkeys(search(case.question)))
        hit = hit_at_k(ranked, case.relevant, k)
        hits += hit
        rr += reciprocal_rank(ranked[:k], case.relevant)
        rec += recall_at_k(ranked, case.relevant, k)
        if not hit:
            misses.append(case.question)
    n = len(cases)
    return Report(k, hits / n, rr / n, rec / n, misses)


# ---------------------------------------------------------------------------
# LLM-as-judge: a model grades faithfulness or relevance on a fixed 1-5 scale.
# ---------------------------------------------------------------------------

JUDGE_PROMPTS = {
    "faithfulness": (
        "You check whether an answer is supported by the context.\n"
        "Score 5 if every claim in the answer is stated in or directly implied by the context,\n"
        "1 if the main claims are unsupported or contradicted.\n\n"
        "Context:\n{context}\n\nAnswer:\n{answer}\n"
    ),
    "relevance": (
        "You check whether an answer addresses the question.\n"
        "Score 5 if it answers the question directly and completely, 1 if it is off-topic.\n\n"
        "Question:\n{question}\n\nAnswer:\n{answer}\n"
    ),
}
_JUDGE_FORMAT = 'Reply with JSON only: {"score": <integer 1-5>, "reason": "<one sentence>"}'


def _last_json_object(text: str) -> dict | None:
    """The last complete JSON object in ``text``, so prose or braces around it don't matter."""
    decoder, found, i = json.JSONDecoder(), None, text.find("{")
    while i != -1:
        try:
            value, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
            continue
        if isinstance(value, dict):
            found = value
        i = text.find("{", end)
    return found


@dataclass
class Verdict:
    score: int
    reason: str


def judge(llm: Callable[[str], str], criterion: str, *, answer: str, question: str = "", context: str = "") -> Verdict:
    """Ask ``llm`` to grade ``answer`` for ``criterion`` ("faithfulness" or "relevance").

    Raises ValueError when the reply isn't the requested JSON with a 1-5 score, so a
    misbehaving judge fails loudly instead of skewing the averages.
    """
    prompt = JUDGE_PROMPTS[criterion].format(question=question, context=context, answer=answer) + _JUDGE_FORMAT
    reply = llm(prompt)
    try:
        data = _last_json_object(reply)
        score = data["score"]
    except (KeyError, TypeError):
        raise ValueError(f"judge reply isn't the requested JSON: {reply[:200]!r}") from None
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        raise ValueError(f"judge score must be an integer 1-5, got {score!r}")
    return Verdict(score, str(data.get("reason", "")))


if __name__ == "__main__":
    ranked = {
        "exit code 137 after deploy": ["pod-oomkilled.md", "cost-spike.md"],
        "NAT charges jumped": ["high-latency-5xx.md", "cost-spike.md"],
    }
    cases = [Case("exit code 137 after deploy", ["pod-oomkilled.md"]), Case("NAT charges jumped", ["cost-spike.md"])]
    print(evaluate_retrieval(lambda q: ranked[q], cases, k=1))
    print(evaluate_retrieval(lambda q: ranked[q], cases, k=2))
    print("token F1:", round(token_f1("Roll back the deployment", "roll back the release"), 2))
