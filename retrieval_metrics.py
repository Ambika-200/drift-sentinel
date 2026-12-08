
def precision_at_k(retrieved_ids, relevant_ids, k):
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not retrieved_ids:
        return 0.0

    retrieved_top_k = retrieved_ids[:k]

    relevant_retrieved = sum(
        1 for item in retrieved_top_k
        if item in relevant_ids
    )

    return relevant_retrieved / k


def recall_at_k(retrieved_ids, relevant_ids, k):
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0

    retrieved_top_k = retrieved_ids[:k]

    relevant_retrieved = sum(
        1 for item in retrieved_top_k
        if item in relevant_ids
    )

    return relevant_retrieved / len(relevant_ids)


def reciprocal_rank(retrieved_ids, relevant_ids):
    for rank, item in enumerate(retrieved_ids, start=1):

        if item in relevant_ids:
            return 1 / rank

    return 0.0


def mean_reciprocal_rank(results):
    if not results:
        return 0.0

    total_reciprocal_rank = sum(
        reciprocal_rank(
            result["retrieved_ids"],
            result["relevant_evidence_ids"]
        )
        for result in results
    )

    return total_reciprocal_rank / len(results)
