
from rag_engine import retrieve_for_requirements

requirements = [
    {
        "id": "REQ-LOGIN",
        "description": "Users must be able to log in securely."
    },
    {
        "id": "REQ-REGISTER",
        "description": "Users must be able to register a new account."
    },
    {
        "id": "REQ-DELETE",
        "description": "Users must be able to delete their accounts."
    }
]

results = retrieve_for_requirements(requirements)

for result in results:

    print("\nRequirement:", result["requirement"])

    for evidence in result["retrieved_evidence"]:

        print("File:", evidence["file"])
        print("Similarity:", evidence["similarity_score"])
        print(
            "Classification:",
            evidence["verification"]["classification"]
        )
        print(
            "Reason:",
            evidence["verification"]["reason"]
        )
