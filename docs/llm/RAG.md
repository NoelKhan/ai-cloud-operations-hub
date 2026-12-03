# Retrieval-augmented generation (RAG)

Notes for the LLM phase of the [roadmap](../3MONTH_ROADMAP.md): week 7-8 (recommendations
engine) and week 9-10 (runbook generation and knowledge-base search). The working code is
[`src/backend/services/runbook_rag`](../../src/backend/services/runbook_rag/), a
dependency-free pipeline over incident runbooks with tests. The other LLM pages
(function calling, prompting, evaluation) are listed in [README.md](README.md).

## Why RAG here

An LLM on its own doesn't know this platform's runbooks, cost history or incident
timeline, and it will invent plausible commands when asked. RAG retrieves the relevant
documents first and asks the model to answer only from them, with citations. That gives:

- answers grounded in the team's own procedures, which change without retraining;
- sources an on-call engineer can check before running anything;
- an honest "no runbook covers this" when retrieval finds nothing.

## The pipeline

| Step          | What happens                                               | In `rag.py`                    |
| ------------- | ---------------------------------------------------------- | ------------------------------ |
| Load          | Read documents and keep where each came from               | `load_documents`               |
| Split         | Cut into overlapping chunks small enough to embed and cite | `split_markdown`, `split_text` |
| Embed + index | Turn chunks into vectors; build a keyword index too        | `RunbookIndex.add`             |
| Retrieve      | Find the best chunks for the question                      | `RunbookIndex.search`          |
| Augment       | Number the chunks and put them in the prompt               | `build_prompt`                 |
| Generate      | Call the model; return the answer and its sources          | `answer`                       |

The embedder and the LLM are plain callables passed in, so the same code runs with
OpenAI, a local model, or nothing (the default `HashingEmbedder` and extractive answers).

### Wiring in OpenAI

Run this from `src/backend/services/runbook_rag/`, where `rag.py` and `runbooks/` are
(`pip install openai`, and set `OPENAI_API_KEY`).

```python
from pathlib import Path

from openai import OpenAI

from rag import RunbookIndex, answer, load_documents

client = OpenAI()  # reads OPENAI_API_KEY


def embed(texts):
    resp = client.embeddings.create(model="text-embedding-3-small", input=list(texts))
    return [d.embedding for d in resp.data]


def llm(prompt):
    resp = client.chat.completions.create(
        model="gpt-4o-mini", temperature=0, messages=[{"role": "user", "content": prompt}]
    )
    return resp.choices[0].message.content


index = RunbookIndex(embedder=embed)
index.add(load_documents(Path("runbooks")))
print(answer(index, "pods OOMKilled after deploy", llm=llm).text)
```

Use `temperature=0` for operational answers. Model names change, so read them from config.

## Chunking

- **Split by structure first.** Markdown headings, then paragraphs, lines, sentences and
  words as a last resort. Prefix each chunk with its heading path ("Pods OOMKilled > Fix")
  so a chunk retrieved alone still says what it is about.
- **Size.** 300-1,000 characters for procedural docs. Smaller chunks give sharper
  retrieval but less context per hit; bigger chunks the opposite.
- **Overlap.** 10-20% of the chunk size, so a step cut at a boundary still appears whole.
- **Keep metadata.** Source path, section, service and last-updated date. Metadata lets
  you filter ("only Kubernetes runbooks") and cite.
- **Parent-document retrieval.** Search small chunks but send the whole section (the
  parent) to the model, when sections are short enough to fit.

## Embeddings

An embedding maps text to a vector so that similar meanings land close together.
Compare vectors with cosine similarity (or dot product on normalised vectors).

| Model                                    | Dims | Notes                                                    |
| ---------------------------------------- | ---- | -------------------------------------------------------- |
| OpenAI `text-embedding-3-small`          | 1536 | Cheap, good default; can be shortened with `dimensions=` |
| OpenAI `text-embedding-3-large`          | 3072 | Better recall, higher cost                               |
| `sentence-transformers/all-MiniLM-L6-v2` | 384  | Local, fast, fine for English                            |
| `BAAI/bge-base-en-v1.5`                  | 768  | Strong local retrieval model                             |

Practice:

- Embed queries and documents with the **same** model; re-embed everything when you change it.
- Batch requests (100-1,000 texts per call) and cache vectors by content hash.
- Normalise vectors if the store uses dot product.

## Vector stores

| Store                      | Runs                      | Good for                                       |
| -------------------------- | ------------------------- | ---------------------------------------------- |
| In memory (as in `rag.py`) | In process                | Tests, a few thousand chunks                   |
| FAISS                      | In process, saved to disk | Large local indexes, no server                 |
| Chroma                     | Embedded or server        | Prototypes with metadata filters               |
| pgvector                   | Postgres extension        | This hub: one database for data and vectors    |
| Qdrant / Weaviate / Milvus | Server or cloud           | Large scale, filtering, hybrid search built in |
| Pinecone                   | Managed                   | No operations work                             |

FAISS (`pip install faiss-cpu numpy`), continuing from the OpenAI example above, which
defines `index` and `embed`:

```python
import faiss
import numpy as np

texts = [c.text for c in index.chunks]  # chunks from a RunbookIndex, embed() from above
question = "pods OOMKilled after deploy"
vectors = np.asarray(embed(texts), dtype="float32")
faiss.normalize_L2(vectors)                 # cosine similarity via inner product
faiss_index = faiss.IndexFlatIP(vectors.shape[1])  # exact; IndexHNSWFlat for approximate
faiss_index.add(vectors)

query = np.asarray(embed([question]), dtype="float32")
faiss.normalize_L2(query)
scores, ids = faiss_index.search(query, 4)
best = [texts[i] for i in ids[0] if i >= 0]  # FAISS pads with -1 when there are fewer than 4
faiss.write_index(faiss_index, "runbooks.faiss")
```

For the hub, pgvector is the natural fit: Postgres is already in the stack, and an
`ivfflat` or `hnsw` index on the embedding column handles runbook-sized corpora easily.

## Retrieval strategies

- **Similarity search.** Top-k by vector similarity. Start with k = 3-5.
- **Hybrid search.** Combine keyword ranking (BM25) with vector similarity. Keywords catch
  exact identifiers (`OOMKilled`, `504`, service names) that embeddings blur; vectors catch
  paraphrases. Merge the lists with reciprocal rank fusion, as `rag.py` does.
- **MMR (maximal marginal relevance).** Pick results that are relevant but not near-copies
  of each other.
- **Multi-query.** Have the LLM rewrite the question three ways, retrieve for each, and
  merge. This helps vague questions.
- **Self-query.** Have the LLM turn "Kubernetes runbooks updated this year about memory"
  into a metadata filter plus a search string.
- **Re-ranking.** Retrieve 20-50 candidates cheaply, then re-score them with a
  cross-encoder (for example `BAAI/bge-reranker-base` or a hosted rerank API) and keep the top 4.
- **Contextual compression.** Ask the LLM to keep only the sentences of each chunk that
  bear on the question before generating. This saves tokens on long documents.

## Prompting for grounded answers

The prompt in `rag.py` does the three things that matter:

1. It says to answer **only** from the excerpts.
2. It numbers the excerpts and asks for `[n]` citations.
3. It allows "I don't know" when the excerpts don't cover the question.

For a conversation, first rewrite the follow-up question into a standalone one, using the
chat history, then retrieve with that. Retrieving with "what about the other cluster?"
finds nothing useful.

Routing to different chains (for example a technical runbook chain and a general one)
just needs both chains defined before the router uses them:

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
technical_chain = ChatPromptTemplate.from_template("As an SRE, answer precisely: {question}") | llm
general_chain = ChatPromptTemplate.from_template("Answer briefly: {question}") | llm


def route(inputs: dict):
    return technical_chain if "technical" in inputs["question"].lower() else general_chain


router = RunnableLambda(route)  # router.invoke({"question": "..."}) runs the chosen chain
```

## Evaluation

Evaluate retrieval and generation separately; most bad answers are retrieval misses.

| Measures   | Metric             | How                                                                    |
| ---------- | ------------------ | ---------------------------------------------------------------------- |
| Retrieval  | Hit rate at k, MRR | A labelled set of questions with the runbook that answers each         |
| Retrieval  | Context precision  | Share of retrieved chunks that are relevant                            |
| Generation | Faithfulness       | Every claim in the answer is supported by a cited chunk (LLM-as-judge) |
| Generation | Answer relevance   | The answer addresses the question                                      |
| End to end | Correctness        | Compare with reference answers written by the on-call team             |

- Start with 30-50 real questions from past incidents. Add every bad answer as a test case.
- The parametrised `test_search_finds_the_right_runbook` in `runbook_rag/tests` is the
  hit-rate-at-1 check in miniature.
- [EVALUATION.md](EVALUATION.md) has the code: retrieval metrics for CI and an LLM judge
  with a strict output format (`llm_toolkit/evaluation.py`).
- RAGAS, DeepEval and LangSmith automate the LLM-as-judge metrics. Fix the judge model
  and prompt so scores are comparable between runs.

## Production checklist

- **Freshness.** Re-index on runbook change (CI job or webhook); store `updated_at` and
  show it with the answer.
- **Caching.** Cache embeddings by content hash, and answers by (question, index version).
- **Latency.** Embed and retrieve asynchronously; stream the generated answer.
- **Cost.** Track tokens per answer. Cap k and chunk size. Use the small embedding model
  unless evaluation shows the large one helps.
- **Safety.** Never auto-run commands from an answer. Show the cited runbook and require a
  human to act. Strip secrets from indexed documents.
- **Fallback.** If the LLM call fails, return the retrieved passages rather than
  nothing. `answer` does this: it catches the error, returns the passages and sets
  `Answer.error`.

## Where it goes in the hub

- **Week 7-8, recommendations.** Retrieve past cost findings and provider guidance for a
  detected anomaly, then have the LLM explain the likely cause and the fix, with citations.
- **Week 9-10, incident intelligence.** Index the runbooks and post-mortems. On an alert,
  retrieve the closest runbook sections and draft the response steps for the on-call
  engineer to confirm.
- **Next steps for the code:**
  - swap the in-memory index for pgvector;
  - add a FastAPI endpoint next to `cost_analyzer`;
  - build an evaluation set from real incidents.
