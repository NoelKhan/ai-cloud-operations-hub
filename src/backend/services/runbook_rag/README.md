# Runbook RAG

Retrieval-augmented answers over incident runbooks, for the hub's LLM phase (roadmap
weeks 7-10). It uses only the Python standard library: embeddings and the LLM are
injected callables, so it runs offline and in tests without an API key.

```bash
python rag.py "pods keep getting OOMKilled after a deploy"   # search the sample runbooks
python -m pytest -q                                          # 26 tests
```

- `rag.py` holds the whole pipeline:
  - markdown-aware chunking with overlap;
  - BM25 keyword search plus embedding search, merged with reciprocal rank fusion;
  - a numbered, cited prompt;
  - `answer()` with an optional LLM.
- `runbooks/` holds sample runbooks: OOMKilled pods, a 5xx/latency spike, and a cost spike.

See [docs/llm/RAG.md](../../../../docs/llm/RAG.md) for the concepts, for wiring in OpenAI
or a vector store, and for evaluation.
