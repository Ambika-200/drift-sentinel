
import pytest

from retrieval_metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank
)


def test_precision_at_k():
    retrieved = ["A", "B", "C"]
    relevant = {"A"}

    assert precision_at_k(retrieved, relevant, 3) == pytest.approx(1 / 3)


def test_recall_at_k():
    retrieved = ["A", "B", "C"]
    relevant = {"A", "D"}

    assert recall_at_k(retrieved, relevant, 3) == pytest.approx(0.5)


def test_precision_empty_results():
    assert precision_at_k([], {"A"}, 3) == 0.0


def test_recall_no_relevant_results():
    assert recall_at_k(["A", "B"], set(), 3) == 0.0


def test_invalid_k():
    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A"}, 0)


def test_fewer_results_than_k():
    assert precision_at_k(["A"], {"A"}, 3) == pytest.approx(1 / 3)


def test_reciprocal_rank_first_result():
    assert reciprocal_rank(
        ["A", "B", "C"], {"A"}
    ) == 1.0


def test_reciprocal_rank_second_result():
    assert reciprocal_rank(
        ["A", "B", "C"], {"B"}
    ) == 0.5


def test_reciprocal_rank_no_relevant_result():
    assert reciprocal_rank(
        ["A", "B", "C"], {"D"}
    ) == 0.0


def test_mean_reciprocal_rank():
    results = [
        {
            "retrieved_ids": ["A", "B", "C"],
            "relevant_evidence_ids": {"A"}
        },
        {
            "retrieved_ids": ["A", "B", "C"],
            "relevant_evidence_ids": {"B"}
        },
        {
            "retrieved_ids": ["A", "B", "C"],
            "relevant_evidence_ids": {"D"}
        }
    ]

    assert mean_reciprocal_rank(results) == pytest.approx(0.5)


def test_mean_reciprocal_rank_empty_results():
    assert mean_reciprocal_rank([]) == 0.0
