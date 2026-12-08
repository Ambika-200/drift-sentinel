
import pytest

from evaluate_retrieval import generate_evaluation_summary


def test_evaluation_summary_metrics():
    results = [
        {
            "precision": 1.0,
            "recall": 1.0,
            "has_relevant_evidence": True,
            "correctly_rejected": False,
            "retrieved_ids": ["A", "B"],
            "relevant_evidence_ids": {"A"}
        },
        {
            "precision": 1.0,
            "recall": 1.0,
            "has_relevant_evidence": True,
            "correctly_rejected": False,
            "retrieved_ids": ["A", "B"],
            "relevant_evidence_ids": {"B"}
        },
        {
            "precision": 1.0,
            "recall": 1.0,
            "has_relevant_evidence": True,
            "correctly_rejected": False,
            "retrieved_ids": ["A", "B"],
            "relevant_evidence_ids": {"C"}
        },
        {
            "precision": 0.0,
            "recall": 0.0,
            "has_relevant_evidence": False,
            "correctly_rejected": True,
            "retrieved_ids": [],
            "relevant_evidence_ids": set()
        },
        {
            "precision": 0.0,
            "recall": 0.0,
            "has_relevant_evidence": False,
            "correctly_rejected": True,
            "retrieved_ids": [],
            "relevant_evidence_ids": set()
        }
    ]

    summary = generate_evaluation_summary(results)

    assert summary["total_queries"] == 5
    assert summary["positive_queries"] == 3
    assert summary["negative_queries"] == 2
    assert summary["macro_precision"] == pytest.approx(1.0)
    assert summary["macro_recall"] == pytest.approx(1.0)
    assert summary["macro_f1"] == pytest.approx(1.0)
    assert summary["mrr"] == pytest.approx(0.5)
    assert summary["negative_rejection_rate"] == pytest.approx(1.0)


def test_empty_evaluation_results():
    summary = generate_evaluation_summary([])

    assert summary["total_queries"] == 0
    assert summary["macro_precision"] == 0.0
    assert summary["macro_recall"] == 0.0
    assert summary["macro_f1"] == 0.0
    assert summary["mrr"] == 0.0
    assert summary["negative_rejection_rate"] == 0.0


def test_failed_negative_rejection():
    results = [
        {
            "precision": 0.0,
            "recall": 0.0,
            "has_relevant_evidence": False,
            "correctly_rejected": False,
            "retrieved_ids": ["A"],
            "relevant_evidence_ids": set()
        }
    ]

    summary = generate_evaluation_summary(results)

    assert summary["negative_rejection_rate"] == 0.0


def test_macro_f1_calculation():
    results = [
        {
            "precision": 0.5,
            "recall": 1.0,
            "has_relevant_evidence": True,
            "correctly_rejected": False,
            "retrieved_ids": ["A"],
            "relevant_evidence_ids": {"A"}
        }
    ]

    summary = generate_evaluation_summary(results)

    assert summary["macro_f1"] == pytest.approx(0.6667, abs=0.0001)
