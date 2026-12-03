# Evaluating LLM features

You can't improve what you don't measure, and LLM output changes with every prompt, model
and index change. The code is
[`src/backend/services/llm_toolkit/evaluation.py`](../../src/backend/services/llm_toolkit/evaluation.py),
which has tests. The RAG-specific background is in [RAG.md](RAG.md#evaluation).

## What to measure

| Layer               | Question                                     | Metric                            | Needs a model?            |
| ------------------- | -------------------------------------------- | --------------------------------- | ------------------------- |
| Retrieval           | Did we fetch the right runbook?              | hit@k, MRR@k, recall@k            | No                        |
| Answer vs reference | Does it say what the expert said?            | exact match, contains, token F1   | No                        |
| Faithfulness        | Is every claim backed by the retrieved text? | LLM judge, 1-5                    | Yes                       |
| Relevance           | Does it answer the question asked?           | LLM judge, 1-5                    | Yes                       |
| Outcome             | Did the on-call engineer use it?             | acceptance rate, time to mitigate | No, needs production data |

Start with the metrics that need no model. They are free, deterministic, and run in CI.

## A labelled set

Write 30-50 real questions from past incidents and tickets. Each records the documents that
answer it and, optionally, the expert's answer. Add every bad production answer as a new case.

## Retrieval in CI

Run this from `src/backend/services/llm_toolkit/`. It evaluates the runbook index from
`runbook_rag`:

```python
import sys
from pathlib import Path

from evaluation import Case, evaluate_retrieval

rag_dir = Path("../runbook_rag").resolve()
sys.path.insert(0, str(rag_dir))
from rag import RunbookIndex, load_documents  # noqa: E402

index = RunbookIndex(chunk_size=400, overlap=60)
index.add(load_documents(rag_dir / "runbooks"))

cases = [
    Case("pods restart with exit code 137 after deploy", ["pod-oomkilled.md"]),
    Case("504s at the load balancer", ["high-latency-5xx.md"]),
    Case("NAT gateway charges jumped", ["cost-spike.md"]),
]
report = evaluate_retrieval(lambda q: [h.chunk.source for h in index.search(q, k=4)], cases, k=1)
print(report)  # hit@1 1.00  MRR@1 1.00  recall@1 1.00
assert report.hit_rate >= 0.9, report.misses
```

A threshold assertion like the last line turns a quality regression into a failing build.

## Comparing with a reference answer

```python
from evaluation import contains, exact_match, token_f1

answer = "Roll back the deployment with kubectl rollout undo."
reference = "kubectl rollout undo"
print(exact_match(answer, reference), contains(answer, reference), round(token_f1(answer, reference), 2))
```

- `contains` suits short factual references such as a command or a service name.
- `token_f1` suits free text.
- Both normalise case, punctuation and articles first.

## LLM as judge

For faithfulness and relevance, a second model grades the answer. `judge` asks for a fixed
JSON reply, and raises if the reply doesn't match, so a misbehaving judge fails loudly
instead of skewing the averages:

```python
from openai import OpenAI

from evaluation import judge

client = OpenAI()


def llm(prompt: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o", temperature=0, messages=[{"role": "user", "content": prompt}]
    )
    return resp.choices[0].message.content


verdict = judge(
    llm,
    "faithfulness",
    context="Roll back with kubectl rollout undo. Raise the memory limit if it is too low.",
    answer="Roll back the release, then raise the memory limit.",
)
print(verdict.score, verdict.reason)
```

To keep judge scores trustworthy:

- **Fix the judge model and prompt.** Scores are only comparable between runs with the
  same judge.
- **Use a stronger or different model than the one being judged.** Models favour their
  own style.
- **Check the judge against people.** Grade 20 answers by hand and confirm the judge agrees
  before trusting averages.
- **Watch for bias.** Judges favour longer answers and the first of two options. When
  comparing two outputs, score each separately or swap the order and average.

## When to run what

| When                   | What                                                                                   |
| ---------------------- | -------------------------------------------------------------------------------------- |
| Every commit           | Retrieval metrics and string metrics on the labelled set (seconds, no API cost)        |
| Prompt or model change | LLM-judge run on the full set; compare with the last run                               |
| Weekly                 | Sample production answers, then judge and review them by hand; add failures to the set |

Tools such as RAGAS, DeepEval and LangSmith automate judge runs and dashboards. The
metrics are the ones above.
