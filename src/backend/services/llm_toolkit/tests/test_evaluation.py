import pytest

from evaluation import (
    Case,
    contains,
    evaluate_retrieval,
    exact_match,
    hit_at_k,
    judge,
    normalize,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    token_f1,
)


def test_normalize_and_string_metrics():
    assert normalize("The  Pod, restarted!") == "pod restarted"
    assert exact_match("the pod restarted.", "Pod restarted") == 1.0
    assert contains("We rolled back the release.", "rolled back") == 1.0
    assert token_f1("roll back the deployment", "roll back the release") == pytest.approx(2 / 3)
    assert token_f1("", "") == 1.0 and token_f1("x", "") == 0.0 and token_f1("a b", "c d") == 0.0


def test_retrieval_metrics_by_hand():
    ranked, relevant = ["a", "b", "c", "d"], {"b", "d", "z"}
    assert precision_at_k(ranked, relevant, 2) == 0.5
    assert recall_at_k(ranked, relevant, 4) == pytest.approx(2 / 3)
    assert hit_at_k(ranked, relevant, 1) == 0.0 and hit_at_k(ranked, relevant, 2) == 1.0
    assert reciprocal_rank(ranked, relevant) == 0.5 and reciprocal_rank(ranked, {"q"}) == 0.0
    assert precision_at_k([], relevant, 3) == 0.0 and recall_at_k(ranked, set(), 3) == 0.0


def test_evaluate_retrieval_dedupes_chunks_and_lists_misses():
    results = {"q1": ["a.md", "a.md", "b.md"], "q2": ["c.md", "b.md"]}
    report = evaluate_retrieval(lambda q: results[q], [Case("q1", ["b.md"]), Case("q2", ["d.md"])], k=2)
    assert report.hit_rate == 0.5 and report.mrr == 0.25 and report.misses == ["q2"]
    assert "hit@2 0.50" in str(report)
    with pytest.raises(ValueError):
        evaluate_retrieval(lambda q: [], [])


def test_judge_parses_a_strict_reply_and_sends_the_inputs():
    seen = {}

    def llm(prompt):
        seen["prompt"] = prompt
        return 'Sure. {"score": 4, "reason": "One claim is unsupported."}'

    verdict = judge(llm, "faithfulness", context="ctx-text", answer="ans-text")
    assert (verdict.score, verdict.reason) == (4, "One claim is unsupported.")
    assert "ctx-text" in seen["prompt"] and "ans-text" in seen["prompt"] and '"score"' in seen["prompt"]


@pytest.mark.parametrize(
    "reply", ["no json here", '{"score": 9}', '{"score": "4"}', '{"score": true}', '{"reason": "x"}']
)
def test_judge_rejects_replies_that_would_skew_scores(reply):
    with pytest.raises(ValueError):
        judge(lambda p: reply, "relevance", question="q", answer="a")


def test_precision_divides_by_k_and_accepts_any_iterable():
    assert precision_at_k(["a"], iter(["a", "b"]), 4) == 0.25
    assert precision_at_k(["a", "b", "c"], (r for r in ["a", "c"]), 3) == pytest.approx(2 / 3)
    with pytest.raises(ValueError):
        precision_at_k(["a"], ["a"], 0)


def test_mrr_is_cut_at_k_and_unlabelled_cases_are_rejected():
    report = evaluate_retrieval(lambda q: ["x.md", "y.md", "a.md"], [Case("q", ["a.md"])], k=2)
    assert report.mrr == 0.0 and "MRR@2 0.00" in str(report)
    with pytest.raises(ValueError, match="relevant"):
        evaluate_retrieval(lambda q: ["a.md"], [Case("q", [])])


def test_normalize_strips_unicode_punctuation():
    assert normalize("“Roll back” — the release…") == "roll back release"


def test_judge_takes_the_last_json_object_despite_braces_in_prose():
    reply = 'The answer uses {placeholders}. Draft: {"score": 2}. Final: {"score": 5, "reason": "ok"}'
    assert judge(lambda p: reply, "relevance", question="q", answer="a").score == 5
