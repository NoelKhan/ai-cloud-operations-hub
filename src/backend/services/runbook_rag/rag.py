"""Retrieval-augmented generation over incident runbooks (roadmap weeks 7-10).

The pipeline is the standard one: load documents, split them into overlapping chunks,
index the chunks, retrieve the best ones for a question, and build a prompt that asks
the model to answer only from those chunks and cite them.

Everything here is standard-library Python so it runs and tests offline. The two parts
that need a provider are injected instead of imported:

- ``Embedder``: any callable mapping a list of texts to vectors (OpenAI embeddings,
  sentence-transformers, ...). The default ``HashingEmbedder`` is a bag-of-words
  stand-in that needs no model.
- ``LLM``: any callable taking a prompt and returning text. Without one, ``answer``
  returns the retrieved passages (extractive mode); it does the same, noting the error,
  when the LLM call raises, so a provider outage still leaves the on-call engineer
  with the relevant runbook steps.

Retrieval is hybrid: BM25 keyword ranking plus embedding cosine similarity, merged with
reciprocal rank fusion, so exact terms (error codes, service names) and paraphrases
both find the right runbook.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Sequence

Embedder = Callable[[Sequence[str]], list[list[float]]]
LLM = Callable[[str], str]

_TOKEN = re.compile(r"\w[\w\-\.]*")
# Chinese and Japanese are written without spaces, so a "word" token is a whole phrase;
# Korean has spaces but glues particles onto words. Those tokens are indexed as
# overlapping character pairs, so a query matches part of a phrase or word.
_UNSPACED = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")
_STOP = frozenset(
    "a an and are as at be by for from has have how i in is it of on or that the this to "
    "was what when where which with why you your".split()
)


def tokenize(text: str) -> list[str]:
    """Case-folded word tokens without common English stop words; keeps ids like
    ``oom-killed`` and ``v1.2``, and any script's letters (CJK as character pairs)."""
    out: list[str] = []
    for token in _TOKEN.findall(text.casefold()):
        token = token.rstrip(".-")
        if not token or token in _STOP:
            continue
        if _UNSPACED.search(token):
            out.extend(token[i : i + 2] for i in range(max(1, len(token) - 1)))
        else:
            out.append(token)
    return out


@dataclass(frozen=True)
class Chunk:
    text: str
    source: str
    index: int

    @property
    def ref(self) -> str:
        return f"{self.source}#{self.index}"


def split_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split on paragraph, then line, then sentence, then word boundaries.

    Chunks are at most ``chunk_size`` characters and each repeats up to ``overlap``
    characters from the end of the previous one, so a fact cut at a boundary still
    appears whole in one chunk.
    """
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("need chunk_size > 0 and 0 <= overlap < chunk_size")

    # Each piece carries the separator that preceded it, so joined chunks keep their
    # paragraphs and line breaks.
    def pieces(block: str, seps: tuple[str, ...], lead: str) -> list[tuple[str, str]]:
        if len(block) <= chunk_size:
            return [(lead, block)]
        if not seps:  # one unbroken run longer than a chunk: hard cut
            return [(lead if i == 0 else "", block[i : i + chunk_size]) for i in range(0, len(block), chunk_size)]
        sep, rest = seps[0], seps[1:]
        out: list[tuple[str, str]] = []
        for part in block.split(sep):
            # Keep leading spaces: they are a nested list item's indentation.
            part = part.strip("\n").rstrip()
            if part.strip():
                out.extend(pieces(part, rest, sep if out else lead))
        return out

    chunks: list[str] = []
    current = ""
    for sep, piece in pieces(text.strip(), ("\n\n", "\n", ". ", " "), ""):
        if current and len(current) + len(sep) + len(piece) > chunk_size:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            # Start the overlap at a word boundary.
            tail = tail[tail.find(" ") + 1 :] if " " in tail else tail
            current = f"{tail}{sep}{piece}" if tail and len(tail) + len(sep) + len(piece) <= chunk_size else piece
        else:
            current = f"{current}{sep}{piece}" if current else piece
    if current:
        chunks.append(current)
    return chunks


def split_markdown(text: str) -> list[tuple[str, str]]:
    """Split a markdown document at its headings into ``(heading path, body)`` sections.

    The path ("Pods OOMKilled > Fix") is prefixed to each chunk, so a section's steps
    still say which runbook and part they belong to once they are retrieved alone.
    Lines inside ``` or ~~~ code fences are body text, so a ``# comment`` in a shell
    snippet isn't taken for a heading. A document with headings but no body text
    comes back as one section listing its headings, so its titles stay searchable.
    """
    sections: list[tuple[str, str]] = []
    path: list[str] = []
    body: list[str] = []
    headings: list[str] = []
    fence = ""

    def flush() -> None:
        if "".join(body).strip():
            sections.append((" > ".join(path), "\n".join(body).strip()))
        body.clear()

    for line in text.splitlines():
        marker = re.match(r"\s*(```|~~~)", line)
        if marker and (not fence or marker.group(1) == fence):
            fence = "" if fence else marker.group(1)
            body.append(line)
            continue
        m = None if fence else re.match(r"(#{1,6})\s+(.*)", line)
        if m:
            flush()
            del path[len(m.group(1)) - 1 :]
            path.append(m.group(2).strip())
            headings.append(m.group(2).strip())
        else:
            body.append(line)
    flush()
    if not sections and headings:
        sections.append(("", "\n".join(headings)))
    return sections


def load_documents(folder: Path, pattern: str = "*.md") -> dict[str, str]:
    """Read every matching file under ``folder``; keys are paths relative to it."""
    return {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in sorted(folder.rglob(pattern))}


class HashingEmbedder:
    """Bag-of-words vectors via feature hashing: no model, no network, deterministic.

    It only matches shared words, so it stands in for a real embedding model in tests
    and offline demos; swap in a provider's embedder for semantic matches.
    """

    def __init__(self, dims: int = 512):
        self.dims = dims

    def __call__(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            v = [0.0] * self.dims
            for token, count in Counter(tokenize(text)).items():
                h = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "big")
                v[h % self.dims] += (1.0 if h & 1 << 63 else -1.0) * (1 + math.log(count))
            vectors.append(v)
        return vectors


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class BM25:
    """Okapi BM25 keyword ranking (k1=1.5, b=0.75)."""

    def __init__(self, docs: Sequence[Sequence[str]], k1: float = 1.5, b: float = 0.75):
        self.docs = [Counter(d) for d in docs]
        self.lengths = [len(d) for d in docs]
        self.avg = sum(self.lengths) / len(docs) if docs else 0.0
        self.k1, self.b = k1, b
        df = Counter(t for d in self.docs for t in d)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: Sequence[str]) -> list[float]:
        out = []
        for tf, length in zip(self.docs, self.lengths):
            s = 0.0
            for t in query:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
            out.append(s)
        return out


def reciprocal_rank_fusion(rankings: Iterable[Sequence[int]], k: int = 60) -> list[tuple[int, float]]:
    """Merge ranked lists of ids into (id, score), best first; an id ranked high in any
    list rises (Cormack et al. 2009)."""
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            score[item] = score.get(item, 0.0) + 1.0 / (k + rank + 1)
    return sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))


@dataclass
class Hit:
    chunk: Chunk
    score: float


@dataclass
class Answer:
    text: str
    sources: list[str]
    hits: list[Hit] = field(default_factory=list)
    #: Set when the LLM call failed and ``text`` holds the passages instead.
    error: str | None = None


PROMPT = """You are an SRE assistant. Answer the question using only the runbook excerpts below.
Cite the excerpts you used as [n]. If they don't contain the answer, say you don't know
rather than guessing.

{context}

Question: {question}
Answer:"""


class RunbookIndex:
    """Chunks, embeds and searches a set of documents."""

    def __init__(self, embedder: Embedder | None = None, chunk_size: int = 800, overlap: int = 120):
        self.embed = embedder or HashingEmbedder()
        self.chunk_size, self.overlap = chunk_size, overlap
        self.chunks: list[Chunk] = []
        self.vectors: list[list[float]] = []
        self._bm25: BM25 | None = None

    def add(self, documents: dict[str, str]) -> int:
        """Index ``{source: text}``; returns the number of chunks added.

        Adding a source again replaces its earlier chunks. Chunks are numbered from 0
        within each source, so ``Chunk.ref`` ("pod-oomkilled.md#2") is a stable citation.
        """
        keep = [i for i, c in enumerate(self.chunks) if c.source not in documents]
        self.chunks = [self.chunks[i] for i in keep]
        self.vectors = [self.vectors[i] for i in keep]
        new: list[Chunk] = []
        for source, body in documents.items():
            sections = split_markdown(body) if source.endswith(".md") else [("", body)]
            parts: list[str] = []
            for heading, text in sections:
                # The heading path may use at most half the chunk, so chunk_size is a hard limit.
                limit = self.chunk_size // 2
                if len(heading) + 1 > limit:
                    heading = heading[: max(limit - 2, 0)] + "…"
                prefix = f"{heading}\n" if heading else ""
                size = self.chunk_size - len(prefix)
                parts += [prefix + part for part in split_text(text, size, min(self.overlap, size - 1))]
            new += [Chunk(text, source, i) for i, text in enumerate(parts)]
        self.chunks += new
        self.vectors += self.embed([c.text for c in new])
        self._bm25 = BM25([tokenize(c.text) for c in self.chunks])
        return len(new)

    def search(self, query: str, k: int = 4, min_score: float = 0.0) -> list[Hit]:
        """Hybrid search; ``Hit.score`` is the fused reciprocal-rank score."""
        if not self.chunks:
            return []
        assert self._bm25 is not None
        n = len(self.chunks)
        keyword = self._bm25.scores(tokenize(query))
        qv = self.embed([query])[0]
        semantic = [cosine(qv, v) for v in self.vectors]
        by_keyword = [i for i in sorted(range(n), key=lambda i: -keyword[i]) if keyword[i] > 0]
        by_semantic = [i for i in sorted(range(n), key=lambda i: -semantic[i]) if semantic[i] > 0]
        # Equal scores keep document order in each list, so ties get adjacent ranks
        # rather than equal fused scores; fine for ranking, not for comparing scores.
        fused = reciprocal_rank_fusion([by_keyword, by_semantic])
        return [Hit(self.chunks[i], s) for i, s in fused[:k] if s > min_score]


def build_prompt(question: str, hits: Sequence[Hit]) -> str:
    context = "\n\n".join(f"[{n}] ({h.chunk.ref})\n{h.chunk.text}" for n, h in enumerate(hits, 1))
    return PROMPT.format(context=context or "(no excerpts found)", question=question)


def answer(index: RunbookIndex, question: str, llm: LLM | None = None, k: int = 4) -> Answer:
    """Retrieve, then generate with ``llm``.

    Without an LLM, or when the call raises (timeout, outage, rate limit), the answer is
    the retrieved passages themselves; ``Answer.error`` says why in the second case.
    """
    hits = index.search(question, k=k)
    sources = list(dict.fromkeys(h.chunk.source for h in hits))
    if not hits:
        return Answer("No runbook covers this yet.", [], [])
    passages = "\n\n".join(f"[{n}] {h.chunk.text}" for n, h in enumerate(hits, 1))
    if llm is None:
        return Answer(passages, sources, hits)
    try:
        return Answer(llm(build_prompt(question, hits)).strip(), sources, hits)
    except Exception as exc:  # any provider failure: fall back to the runbook text
        return Answer(passages, sources, hits, error=f"{type(exc).__name__}: {exc}")


def main() -> None:
    import sys

    folder = Path(__file__).with_name("runbooks")
    index = RunbookIndex(chunk_size=500, overlap=80)
    count = index.add(load_documents(folder))
    question = " ".join(sys.argv[1:]) or "pods keep getting OOMKilled after a deploy"
    print(f"Indexed {count} chunks from {folder.name}/\nQ: {question}\n")
    result = answer(index, question, k=2)
    print(result.text)
    print("\nSources:", ", ".join(result.sources))


if __name__ == "__main__":
    main()
