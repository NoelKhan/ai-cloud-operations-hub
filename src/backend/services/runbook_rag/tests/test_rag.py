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


def test_split_text_keeps_short_text_whole_and_rejects_bad_overlap():
    assert split_text("short note") == ["short note"]
    with pytest.raises(ValueError):
        split_text("x", chunk_size=10, overlap=10)


def test_split_text_hard_cuts_an_unbroken_run():
    assert split_text("x" * 25, chunk_size=10, overlap=0) == ["x" * 10, "x" * 10, "x" * 5]


def test_hashing_embedder_is_deterministic_and_similarity_follows_shared_words():
    embed = HashingEmbedder()
    a, b, c = embed(["memory limit oomkilled pod", "pod oomkilled memory", "nat gateway cost"])
    assert embed(["memory limit oomkilled pod"])[0] == a
    assert cosine(a, b) > 0.5 > abs(cosine(a, c))


def test_bm25_ranks_the_document_with_the_rare_term_first():
    scores = BM25([["latency", "slo"], ["oomkilled", "memory"], ["memory", "cost"]]).scores(["oomkilled"])
    assert scores.index(max(scores)) == 1 and scores[0] == 0


def test_reciprocal_rank_fusion_rewards_agreement():
    fused = reciprocal_rank_fusion([[1, 2, 3], [2, 1, 3]])
    assert [i for i, _ in fused][:2] in ([1, 2], [2, 1]) and fused[-1][0] == 3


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


def test_answer_without_llm_returns_the_passages(index):
    result = answer(index, "unattached EBS volumes", k=1)
    assert result.text.startswith("[1] ") and result.sources == ["cost-spike.md"]
