# Prompting

Prompt techniques that hold up in production, with the hub's tasks as examples. Each
pattern is a function in
[`src/backend/services/llm_toolkit/prompts.py`](../../src/backend/services/llm_toolkit/prompts.py),
which has tests. Keeping prompts in code means they are versioned and reviewed like
everything else.

## Basics

- **Be specific about the task, the audience and the format.** "Summarise for the on-call
  engineer in at most 5 bullets" beats "summarise".
- **Give the model the data.** Paste the logs, timeline or runbook into the prompt, or
  retrieve them ([RAG.md](RAG.md)). Don't rely on what the model remembers.
- **Constrain the output** so code can parse it: a fixed label, a final `Answer:` line, or JSON.
- **Use `temperature=0`** for anything operational. Use higher values only when you want
  variety, as in self-consistency.
- **Version prompts and evaluate changes** ([EVALUATION.md](EVALUATION.md)).
  A one-word change can move accuracy by several points.

## Classification (zero-shot and few-shot)

This is ticket routing, a planned hub feature. List the labels and ask for exactly one,
then parse strictly:

```python
from prompts import classify, parse_label  # run from src/backend/services/llm_toolkit/

labels = ["billing", "outage", "access-request"]
prompt = classify(
    "I can't log into the staging cluster",
    labels,
    examples=[("Invoice for March is wrong", "billing"), ("Checkout returns 503", "outage")],
)
reply = "access-request"  # what the model returned
print(parse_label(reply, labels))  # anything that isn't exactly a label gives None
```

- Zero-shot (no examples) is enough for obvious labels.
- Add 2-5 examples (few-shot) when the labels need judgment or a house style. Cover
  every label, and include the hard cases.

## Reasoning (chain of thought and self-consistency)

For multi-step questions, such as "is this cost spike explained by the autoscaling
events?", ask for the reasoning first, then a marked final line:

```python
from prompts import final_answer, majority, step_by_step

prompt = step_by_step("Spend rose 40% on 3 May; nodes went from 10 to 14 at 02:00. Is scaling the cause?")
replies = [  # the same prompt sampled three times at temperature 0.7
    "Nodes +40%...\nAnswer: yes",
    "Scaling matches the time...\nAnswer: yes",
    "Unclear...\nAnswer: no",
]
print(majority(final_answer(r) for r in replies))  # "yes": self-consistency vote
```

- Self-consistency costs N calls, so use it for decisions, not for chat.
- Reasoning models do this internally. For them, ask for the conclusion and its evidence.

## Structured output

The portable fallback when the provider has no schema-constrained mode:

```python
import json

from prompts import json_output

prompt = json_output(
    "Extract the incident fields from: 'checkout 5xx since 10:02, sev2'.",
    {"service": "service name", "severity": "sev1-sev4", "start": "HH:MM"},
)
reply = '{"service": "checkout", "severity": "sev2", "start": "10:02"}'  # what the model returned
data = json.loads(reply)  # then validate fields and types before using them
```

Prefer the API's structured-output or JSON-schema mode where it exists; see
[FUNCTION_CALLING.md](FUNCTION_CALLING.md#structured-output).

## Roles and constraints

A role sets tone and expertise. Explicit constraints do most of the work:

```python
from prompts import summarize_incident

print(summarize_incident("10:02 checkout 5xx rise\n10:05 paged\n10:09 rolled back v142\n10:15 recovered"))
```

The constraints in that prompt are "use only facts from the timeline, write 'unknown'
otherwise" and "keep timestamps exactly". They are what stop invented root causes.

## Reducing hallucinations

- **Ground the prompt.** Supply the context, and say "answer only from it" and
  "say you don't know otherwise".
- **Ask for citations** of the excerpts used, then check that they exist (`rag.py` numbers them).
- **Self-critique.** A second pass lists the errors in a draft and rewrites it:

  ```python
  from prompts import critique

  print(critique("Summarise the incident for the status page.", "Checkout was down for 2 hours due to DNS."))
  ```

- **Validate in code.** Parse labels strictly, check JSON fields, and reject
  out-of-range numbers.

## More techniques, and when to use them

| Technique        | Use it for                                                               | Cost                  |
| ---------------- | ------------------------------------------------------------------------ | --------------------- |
| Zero-shot        | Clear, common tasks                                                      | 1 call                |
| Few-shot         | House style, fuzzy labels                                                | 1 call, longer prompt |
| Chain of thought | Multi-step reasoning                                                     | 1 call, longer output |
| Self-consistency | High-stakes single answers                                               | N calls               |
| Tree of thoughts | Planning with alternatives (rare in operations)                          | Many calls            |
| ReAct / tools    | Answers that need live data ([FUNCTION_CALLING.md](FUNCTION_CALLING.md)) | Several calls         |
| Self-critique    | Customer-facing text                                                     | 2 calls               |

## Prompting, RAG or fine-tuning

- **Prompting** first. It is cheap, fast to change and easy to evaluate.
- **RAG** when the model needs your facts (runbooks, past incidents, cost history),
  which change often.
- **Fine-tuning** only when you need a consistent style or format that prompting can't
  reach, or a smaller, cheaper model for a narrow task. You need a few hundred to a few
  thousand good examples (chat-format JSONL for OpenAI). It doesn't teach new facts
  reliably; use RAG for that.
