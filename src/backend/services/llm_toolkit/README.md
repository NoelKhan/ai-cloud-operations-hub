# LLM toolkit

Standard-library building blocks for the hub's LLM features (roadmap weeks 7-10). Model
calls are injected, so everything runs offline and in tests.

| Module          | What it does                                                                                                           | Notes                                                           |
| --------------- | ---------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `tools.py`      | Tool definitions from Python functions; runs model tool calls with validation and approval for actions                 | [FUNCTION_CALLING.md](../../../../docs/llm/FUNCTION_CALLING.md) |
| `evaluation.py` | Retrieval metrics (hit@k, MRR, recall), answer metrics (token F1 and others), an LLM judge with a strict output format | [EVALUATION.md](../../../../docs/llm/EVALUATION.md)             |
| `prompts.py`    | Classification, step-by-step reasoning with self-consistency, JSON output, roles and constraints, self-critique        | [PROMPTING.md](../../../../docs/llm/PROMPTING.md)               |

```bash
python tools.py        # print the example tools' definitions and run two calls
python -m pytest -q    # 28 tests
```

Retrieval itself lives in [`../runbook_rag`](../runbook_rag/).
