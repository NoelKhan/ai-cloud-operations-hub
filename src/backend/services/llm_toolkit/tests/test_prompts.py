import json

import pytest

from prompts import (
    classify,
    critique,
    final_answer,
    json_output,
    majority,
    parse_label,
    role,
    step_by_step,
    summarize_incident,
)


def test_classify_lists_labels_and_examples_and_ends_ready_for_the_label():
    p = classify("cluster down", ["billing", "outage"], [("invoice wrong", "billing")])
    assert "billing, outage" in p and "Text: invoice wrong\nLabel: billing" in p
    assert p.endswith("Text: cluster down\nLabel:")
    with pytest.raises(ValueError):
        classify("x", [])


def test_parse_label_is_strict():
    labels = ["billing", "access-request"]
    assert parse_label(" Access-Request. ", labels) == "access-request"
    assert parse_label("probably billing", labels) is None


def test_step_by_step_and_self_consistency():
    assert "'Answer:'" in step_by_step("How many pods?")
    assert final_answer("think\nAnswer: 3\nmore\nanswer: 4") == "4"
    assert final_answer("no marker") is None
    assert majority(["4", None, "3", "4"]) == "4" and majority([None]) is None
    assert final_answer("reasoning\n**Answer:** yes") == "yes"
    assert final_answer("- Answer: -5") == "-5"
    assert majority(["42.", "41", "42", " 41 "]) == "42."  # "42." and "42" are one answer


def test_json_output_shows_the_shape():
    p = json_output("Extract the incident fields.", {"service": "service name", "severity": "1-4"})
    shape = json.loads(p.split("in this shape:\n", 1)[1])
    assert shape == {"service": "<service name>", "severity": "<1-4>"}


def test_role_summary_and_critique_carry_their_constraints():
    assert role("a reviewer", "Check it.").startswith("You are a reviewer.")
    s = summarize_incident("10:02 checkout 5xx\n10:09 rollback", max_bullets=3)
    assert "at most 3 bullets" in s and "write 'unknown'" in s and "10:09 rollback" in s
    assert critique("task", "draft").rstrip().endswith("'Revised:'.")
