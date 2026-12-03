# LLM notes

The LLM phase of the [roadmap](../3MONTH_ROADMAP.md) (weeks 7-10). Each page links to
working, tested code under `src/backend/services/`.

| Page                                       | Covers                                                                                                  | Code                        |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------- | --------------------------- |
| [RAG.md](RAG.md)                           | Retrieval-augmented generation: chunking, embeddings, vector stores, hybrid retrieval, grounded prompts | `runbook_rag/`              |
| [FUNCTION_CALLING.md](FUNCTION_CALLING.md) | Tool definitions, the tool-call loop, approval for actions, agents                                      | `llm_toolkit/tools.py`      |
| [PROMPTING.md](PROMPTING.md)               | Prompt techniques, structured output, reducing hallucinations, prompting vs RAG vs fine-tuning          | `llm_toolkit/prompts.py`    |
| [EVALUATION.md](EVALUATION.md)             | Retrieval and answer metrics, LLM as judge, what to run when                                            | `llm_toolkit/evaluation.py` |
