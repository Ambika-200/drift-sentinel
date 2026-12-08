
from rag_engine import retrieve_evidence, verify_evidence

queries = [
    "Users must be able to log in securely.",
    "Users must be able to register a new account.",
    "Users must be able to delete their accounts."
]

for query in queries:

    print("\nRequirement:", query)

    evidence_list = retrieve_evidence(query)

    for evidence in evidence_list:

        result = verify_evidence(evidence)

        print("File:", evidence["file"])
        print("Similarity:", evidence["similarity_score"])
        print("Classification:", result["classification"])
        print("Reason:", result["reason"])
