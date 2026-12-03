import math
from pathlib import Path

import pytest

from rag import (
    BM25,
    HashingEmbedder,
    RunbookIndex,
    answer,
    build_prompt,
    cosine,
    load_documents,
    reciprocal_rank_fusion,
    split_markdown,
    split_text,
    tokenize,
)

RUNBOOKS = Path(__file__).resolve().parents[1] / "runbooks"


@pytest.fixture(scope="module")
def index():
    idx = RunbookIndex(chunk_size=400, overlap=60)
    idx.add(load_documents(RUNBOOKS))
    return idx


def test_tokenize_keeps_identifiers_and_drops_stop_words():
    assert tokenize("Why is the pod OOMKilled? exit-code 137.") == ["pod", "oomkilled", "exit-code", "137"]


def test_split_text_respects_size_and_overlaps():
    text = " ".join(f"word{i}" for i in range(400))
    chunks = split_text(text, chunk_size=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    for a, b in zip(chunks, chunks[1:]):
        assert b.split()[0] in a.split()  # each chunk starts with words from the previous one


def test_split_text_loses_no_words():
    text = "\n\n".join(" ".join(f"p{p}w{i}." for i in range(30)) for p in range(8))
    chunks = split_text(text, chunk_size=150, overlap=30)
    assert set(text.split()) <= {w for c in chunks for w in c.split()}


def test_split_text_keeps_nested_list_indentation():
    text = "- step one\n  - detail a\n  - detail b\n" + "- filler line\n" * 20
    assert "\n  - detail a" in split_text(text, chunk_size=120, overlap=0)[0]


def test_split_text_keeps_short_text_whole_and_rejects_bad_overlap():
    assert split_text("short note") == ["short note"]
    with pytest.raises(ValueError):
        split_text("x", chunk_size=10, overlap=10)


def test_split_text_hard_cuts_an_unbroken_run():
    assert split_text("x" * 25, chunk_size=10, overlap=0) == ["x" * 10, "x" * 10, "x" * 5]


def test_tokenize_handles_unicode_and_strips_before_filtering():
    assert tokenize("Café über Straße") == ["café", "über", "strasse"]
    assert tokenize("It is.") == []  # "is." is a stop word once the full stop goes
    assert tokenize("メモリ不足") == ["メモ", "モリ", "リ不", "不足"]


def test_split_markdown_builds_heading_paths_across_level_jumps():
    doc = "# Disk full\nintro\n### Deep\nd\n## Fix\nf\n# Other\no"
    assert split_markdown(doc) == [
        ("Disk full", "intro"),
        ("Disk full > Deep", "d"),
        ("Disk full > Fix", "f"),
        ("Other", "o"),
    ]


def test_split_markdown_ignores_hashes_inside_code_fences():
    doc = "# Disk full\n## Fix\n```bash\n# find big files\ndu -sh /var/* | sort -h\n```\n~~~\n## not a heading\n~~~"
    [(path, body)] = split_markdown(doc)
    assert path == "Disk full > Fix"
    assert "# find big files" in body and "## not a heading" in body and body.endswith("~~~")


def test_split_markdown_keeps_heading_only_and_empty_documents_sensible():
    assert split_markdown("# Title\n## Part") == [("", "Title\nPart")]
    assert split_markdown("") == []
    idx = RunbookIndex()
    assert idx.add({"titles.md": "# Kafka consumer lag", "empty.md": ""}) == 1
    assert idx.search("kafka lag", k=1)[0].chunk.source == "titles.md"


def test_hashing_embedder_is_deterministic_and_similarity_follows_shared_words():
    embed = HashingEmbedder()
    a, b, c = embed(["memory limit oomkilled pod", "pod oomkilled memory", "nat gateway cost"])
    assert embed(["memory limit oomkilled pod"])[0] == a
    assert cosine(a, b) > 0.5 > abs(cosine(a, c))


def test_bm25_matches_a_hand_computed_score():
    # Two docs, "a" in one: idf = ln(1 + (2 - 1 + .5) / (1 + .5)) = ln 2; doc length equals the average.
    scores = BM25([["a", "b"], ["c", "d"]]).scores(["a"])
    assert scores[0] == pytest.approx(math.log(2) * 1 * 2.5 / (1 + 1.5))
    assert scores[1] == 0


def test_bm25_normalises_length_and_saturates_term_frequency():
    bm = BM25([["x", "y"], ["x", "y", "z", "w", "v", "u"], ["x", "x", "x", "x", "x", "x"], ["q"]])
    short, long_, repeated, _ = bm.scores(["x"])
    assert short > long_  # the same single match counts for more in a shorter document
    one = BM25([["x"] + ["p"] * 5, ["q"]]).scores(["x"])[0]
    assert repeated < 6 * one  # six occurrences are worth far less than six times one


def test_bm25_ranks_the_document_with_the_rare_term_first():
    scores = BM25([["latency", "slo"], ["oomkilled", "memory"], ["memory", "cost"]]).scores(["oomkilled"])
    assert scores.index(max(scores)) == 1 and scores[0] == 0


def test_reciprocal_rank_fusion_rewards_agreement():
    # 2 is second in both lists; 5 and 7 are each first in one. Agreement wins.
    fused = reciprocal_rank_fusion([[5, 2], [7, 2]])
    assert [i for i, _ in fused] == [2, 5, 7]
    assert fused[0][1] == pytest.approx(2 / 62) and fused[1][1] == pytest.approx(1 / 61)


@pytest.mark.parametrize(
    "question, source",
    [
        ("pods restart with exit code 137 after deploy", "pod-oomkilled.md"),
        ("504 errors at the load balancer and p99 over SLO", "high-latency-5xx.md"),
        ("NAT gateway charges made the bill jump", "cost-spike.md"),
    ],
)
def test_search_finds_the_right_runbook(index, question, source):
    assert index.search(question, k=1)[0].chunk.source == source


def test_search_finds_a_runbook_in_japanese():
    idx = RunbookIndex()
    idx.add(
        {"ja.md": "# メモリ不足\nポッドが再起動します。メモリ上限を引き上げてください。", "en.md": "# Disk\nfull disk"}
    )
    assert idx.search("メモリ上限", k=1)[0].chunk.source == "ja.md"


def test_chunks_are_numbered_per_source_and_re_adding_replaces():
    idx = RunbookIndex(chunk_size=60, overlap=0)
    idx.add({"a.md": "# A\n" + "alpha beta gamma delta. " * 6, "b.md": "# B\nshort"})
    refs = [c.ref for c in idx.chunks]
    assert "b.md#0" in refs and len(refs) == len(set(refs))
    assert [c.index for c in idx.chunks if c.source == "a.md"] == list(range(len(refs) - 1))
    idx.add({"b.md": "# B\nreplaced text"})
    assert [c.text for c in idx.chunks if c.source == "b.md"] == ["B\nreplaced text"]
    assert len(idx.vectors) == len(idx.chunks)


def test_chunk_size_is_a_hard_limit_even_with_a_long_heading_path():
    idx = RunbookIndex(chunk_size=100, overlap=20)
    idx.add({"x.md": "# " + "Very long heading " * 10 + "\n## Part\n" + "word " * 100})
    assert max(len(c.text) for c in idx.chunks) <= 100


def test_search_on_empty_index_and_unknown_question():
    assert RunbookIndex().search("anything") == []
    assert answer(RunbookIndex(), "anything").sources == []


def test_prompt_numbers_and_cites_each_excerpt(index):
    hits = index.search("OOMKilled", k=2)
    prompt = build_prompt("Why OOMKilled?", hits)
    assert "[1] (pod-oomkilled.md#" in prompt and "[2]" in prompt
    assert prompt.rstrip().endswith("Question: Why OOMKilled?\nAnswer:")


def test_answer_uses_the_llm_with_the_retrieved_context(index):
    seen = {}

    def fake_llm(prompt: str) -> str:
        seen["prompt"] = prompt
        return " Roll back the release [1]. "

    result = answer(index, "fix OOMKilled pods", llm=fake_llm, k=2)
    assert result.text == "Roll back the release [1]."
    assert result.sources[0] == "pod-oomkilled.md"
    assert "kubectl rollout undo" in seen["prompt"]


def test_answer_falls_back_to_the_passages_when_the_llm_fails(index):
    def down(prompt: str) -> str:
        raise TimeoutError("provider timed out")

    result = answer(index, "fix OOMKilled pods", llm=down, k=2)
    assert result.text.startswith("[1] ") and "kubectl rollout undo" in result.text
    assert result.error == "TimeoutError: provider timed out"
    assert result.sources[0] == "pod-oomkilled.md"


def test_answer_without_llm_returns_the_passages(index):
    result = answer(index, "unattached EBS volumes", k=1)
    assert result.text.startswith("[1] ") and result.sources == ["cost-spike.md"]
