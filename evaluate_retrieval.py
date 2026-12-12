import json
from pathlib import Path

from rag_engine import retrieve_evidence
from retrieval_metrics import (
    precision_at_k,
    recall_at_k,
    mean_reciprocal_rank
)
from evaluation_dataset import EVALUATION_DATASET, PROJECT_ID


def evaluate_retrieval(k=3, min_similarity=0.38):
    results = []

    for test_case in EVALUATION_DATASET:
        requirement_id = test_case["requirement_id"]
        query = test_case["query"]
        relevant_ids = test_case["relevant_evidence_ids"]

        retrieved = retrieve_evidence(
            query,
            top_k=k,
            min_similarity=min_similarity,
            project_id=PROJECT_ID
        )

        retrieved_ids = [
            item["evidence_id"] for item in retrieved
        ]

        precision = precision_at_k(
            retrieved_ids, relevant_ids, k
        )

        recall = recall_at_k(
            retrieved_ids, relevant_ids, k
        )

        results.append({
            "requirement_id": requirement_id,
            "retrieved_ids": retrieved_ids,
            "relevant_evidence_ids": relevant_ids,
            "retrieved_details": [
                {
                    "file": item["file"],
                    "similarity_score": round(
                        item["similarity_score"], 4
                    )
                }
                for item in retrieved
            ],
            "precision": precision,
            "recall": recall,
            "has_relevant_evidence": bool(relevant_ids),
            "correctly_rejected": (
                not relevant_ids and not retrieved_ids
            )
        })

    return results



def generate_evaluation_summary(results):

    positive_results = [
        result for result in results
        if result["has_relevant_evidence"]
    ]

    negative_results = [
        result for result in results
        if not result["has_relevant_evidence"]
    ]

    # Average precision across positive queries only.
    macro_precision = (
        sum(r["precision"] for r in positive_results)
        / len(positive_results)
        if positive_results else 0.0
    )

    # Average recall across positive queries only.
    macro_recall = (
        sum(r["recall"] for r in positive_results)
        / len(positive_results)
        if positive_results else 0.0
    )

    macro_f1 = (
        2 * macro_precision * macro_recall
        / (macro_precision + macro_recall)
        if (macro_precision + macro_recall) > 0
        else 0.0
    )

    # MRR across positive queries only.
    mrr = mean_reciprocal_rank([
        {
            "retrieved_ids": result["retrieved_ids"],
            "relevant_evidence_ids": result["relevant_evidence_ids"]
        }
        for result in positive_results
    ])

    rejection_rate = (
        sum(r["correctly_rejected"] for r in negative_results)
        / len(negative_results)
        if negative_results else 0.0
    )

    return {
        "total_queries": len(results),
        "positive_queries": len(positive_results),
        "negative_queries": len(negative_results),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1": round(macro_f1, 4),
        "mrr": round(mrr, 4),
        "negative_rejection_rate": round(rejection_rate, 4)
    }

if __name__ == "__main__":

    thresholds = [0.25, 0.30, 0.38, 0.45, 0.50]
    baseline_report = []

    for threshold in thresholds:

        print("\n" + "=" * 55)
        print(f"SIMILARITY THRESHOLD: {threshold}")
        print("=" * 55)

        results = evaluate_retrieval(
            k=3,
            min_similarity=threshold
        )

        print("\n--- INDIVIDUAL QUERY RESULTS ---")

        for result in results:
            print(f"\nRequirement: {result['requirement_id']}")
            print(f"Similarity details: {result['retrieved_details']}")
            print(f"Precision@3: {result['precision']:.4f}")
            print(f"Recall@3: {result['recall']:.4f}")
            print(
                f"Correctly rejected: "
                f"{result['correctly_rejected']}"
            )

        summary = generate_evaluation_summary(results)

        print("\n--- OVERALL RESULTS ---")
        print(f"Total queries: {summary['total_queries']}")
        print(f"Positive queries: {summary['positive_queries']}")
        print(f"Negative queries: {summary['negative_queries']}")
        print(f"Macro Precision@3: {summary['macro_precision']}")
        print(f"Macro Recall@3: {summary['macro_recall']}")
        print(f"Macro F1@3: {summary['macro_f1']}")
        print(f"Mean Reciprocal Rank: {summary['mrr']}")
        print(
            "Negative rejection rate:",
            f"{summary['negative_rejection_rate']:.2%}"
        )

        serializable_results = []
        for result in results:
            item = dict(result)
            item["relevant_evidence_ids"] = sorted(
                item["relevant_evidence_ids"]
            )
            serializable_results.append(item)

        baseline_report.append({
            "threshold": threshold,
            "summary": summary,
            "individual_results": serializable_results
        })

    report = {
        "evaluation_method": "Semantic retrieval baseline",
        "project_id": PROJECT_ID,
        "top_k": 3,
        "total_dataset_queries": len(EVALUATION_DATASET),
        "thresholds_tested": thresholds,
        "results": baseline_report
    }

    output_path = Path("semantic_baseline_results.json")
    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(f"\nBaseline report saved to: {output_path}")
