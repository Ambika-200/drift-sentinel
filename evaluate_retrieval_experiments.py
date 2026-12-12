import json
from pathlib import Path

from rag_engine import (
    retrieve_evidence,
    retrieve_bm25_evidence,
    retrieve_hybrid_evidence
)
from retrieval_metrics import (
    precision_at_k,
    recall_at_k
)
from evaluation_dataset import EVALUATION_DATASET, PROJECT_ID
from evaluate_retrieval import generate_evaluation_summary


TOP_K = 3
THRESHOLDS = [0.25, 0.30, 0.38, 0.45, 0.50]


def evaluate_method(method, threshold=None):
    results = []

    for test_case in EVALUATION_DATASET:
        query = test_case["query"]
        requirement_id = test_case["requirement_id"]
        relevant_ids = test_case["relevant_evidence_ids"]

        if method == "semantic":
            retrieved = retrieve_evidence(
                query,
                top_k=TOP_K,
                min_similarity=threshold,
                project_id=PROJECT_ID
            )

        elif method == "bm25":
            retrieved = retrieve_bm25_evidence(
                query,
                top_k=TOP_K,
                project_id=PROJECT_ID
            )

        elif method == "hybrid":
            retrieved = retrieve_hybrid_evidence(
                query,
                top_k=TOP_K,
                min_similarity=threshold,
                project_id=PROJECT_ID
            )

        else:
            raise ValueError(f"Unknown retrieval method: {method}")

        retrieved_ids = [
            item["evidence_id"] for item in retrieved
        ]

        results.append({
            "requirement_id": requirement_id,
            "retrieved_ids": retrieved_ids,
            "relevant_evidence_ids": sorted(relevant_ids),
            "retrieved_details": [
                {
                    "file": item.get("file"),
                    "similarity_score": item.get(
                        "similarity_score"
                    ),
                    "bm25_score": item.get("bm25_score"),
                    "rrf_score": item.get("rrf_score"),
                    "hybrid_rrf_score": item.get(
                        "hybrid_rrf_score"
                    )
                }
                for item in retrieved
            ],
            "precision": precision_at_k(
                retrieved_ids, relevant_ids, TOP_K
            ),
            "recall": recall_at_k(
                retrieved_ids, relevant_ids, TOP_K
            ),
            "has_relevant_evidence": bool(relevant_ids),
            "correctly_rejected": (
                not relevant_ids and not retrieved_ids
            )
        })

    return {
        "method": method,
        "threshold": threshold,
        "summary": generate_evaluation_summary(results),
        "individual_results": results
    }


def main():
    report = {
        "evaluation_method": "Semantic vs BM25 vs Hybrid",
        "project_id": PROJECT_ID,
        "top_k": TOP_K,
        "total_dataset_queries": len(EVALUATION_DATASET),
        "thresholds_tested": THRESHOLDS,
        "results": []
    }

    print("Running semantic experiments...")

    for threshold in THRESHOLDS:
        report["results"].append(
            evaluate_method("semantic", threshold)
        )

    print("Running BM25 experiment...")

    report["results"].append(
        evaluate_method("bm25")
    )

    print("Running hybrid experiments...")

    for threshold in THRESHOLDS:
        report["results"].append(
            evaluate_method("hybrid", threshold)
        )

    output_path = Path("retrieval_experiment_results.json")

    output_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nEXPERIMENT COMPLETED")
    print("Saved:", output_path)
    print("Total experiment runs:", len(report["results"]))

    for result in report["results"]:
        summary = result["summary"]

        print(
            f"{result['method']:8} | "
            f"threshold={str(result['threshold']):5} | "
            f"F1={summary['macro_f1']:.4f} | "
            f"MRR={summary['mrr']:.4f} | "
            f"Negative rejection="
            f"{summary['negative_rejection_rate']:.4f}"
        )


if __name__ == "__main__":
    main()
