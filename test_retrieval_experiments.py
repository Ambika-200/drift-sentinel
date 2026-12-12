import pytest

from rag_engine import reciprocal_rank_fusion, detect_requirement_intent


def test_rrf_combines_scores_from_multiple_rankings():

    result = reciprocal_rank_fusion(
        [
            ["A", "B", "C"],
            ["B", "A", "D"]
        ],
        k=60
    )

    assert result["A"] == pytest.approx(1 / 61 + 1 / 62)
    assert result["B"] == pytest.approx(1 / 62 + 1 / 61)
    assert result["C"] == pytest.approx(1 / 63)
    assert result["D"] == pytest.approx(1 / 63)


def test_rrf_ignores_duplicates_within_same_ranking():

    result = reciprocal_rank_fusion(
        [["A", "B", "A", "C"]],
        k=60
    )

    assert result["A"] == pytest.approx(1 / 61)
    assert result["B"] == pytest.approx(1 / 62)
    assert result["C"] == pytest.approx(1 / 64)


def test_rrf_returns_empty_dictionary_for_empty_rankings():

    assert reciprocal_rank_fusion([]) == {}


def test_rrf_rejects_zero_or_negative_k():

    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["A"]], k=0)

    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["A"]], k=-1)
from unittest.mock import patch

from rag_engine import retrieve_bm25_evidence


def test_bm25_returns_empty_for_project_without_records():

    with patch("rag_engine.collection") as mock_collection:
        mock_collection.get.return_value = {"ids": []}

        result = retrieve_bm25_evidence(
            "user login authentication",
            project_id="test-project"
        )

    assert result == []


def test_bm25_rejects_empty_query():

    with pytest.raises(ValueError):
        retrieve_bm25_evidence("")


def test_bm25_rejects_invalid_top_k():

    with pytest.raises(ValueError):
        retrieve_bm25_evidence(
            "user login",
            top_k=0
        )


def test_bm25_retrieves_relevant_code_and_respects_top_k():

    records = {
        "ids": ["login-1", "payment-1", "login-2"],
        "documents": [
            "def authenticate_user(username, password): verify_credentials(username, password)",
            "def process_payment(amount): stripe.create_payment_intent(amount)",
            "def create_login_session(user): create_session(user)"
        ],
        "metadatas": [
            {"file": "auth/login.py", "language": "python"},
            {"file": "payment.py", "language": "python"},
            {"file": "auth/session.py", "language": "python"}
        ]
    }

    with patch("rag_engine.collection") as mock_collection:
        mock_collection.get.return_value = records

        result = retrieve_bm25_evidence(
            "authenticate user login credentials",
            top_k=1,
            project_id="test-project"
        )

    assert len(result) == 1
    assert result[0]["file"] in [
        "auth/login.py",
        "auth/session.py"
    ]
    assert result[0]["bm25_score"] > 0
    assert result[0]["rrf_score"] > 0

from rag_engine import retrieve_hybrid_evidence


def test_hybrid_returns_empty_for_project_without_records():

    with patch("rag_engine.collection") as mock_collection:
        mock_collection.get.return_value = {"ids": []}

        result = retrieve_hybrid_evidence(
            "user login",
            project_id="test-project"
        )

    assert result == []


def test_hybrid_rejects_empty_query():

    with pytest.raises(ValueError):
        retrieve_hybrid_evidence("")


def test_hybrid_rejects_invalid_parameters():

    with pytest.raises(ValueError):
        retrieve_hybrid_evidence("login", top_k=0)

    with pytest.raises(ValueError):
        retrieve_hybrid_evidence("login", min_similarity=1.5)


def test_hybrid_combines_rankings_and_respects_top_k():

    semantic_results = [
        {
            "evidence_id": "A",
            "file": "auth/login.py",
            "code": "authenticate user",
            "similarity_score": 0.85
        },
        {
            "evidence_id": "B",
            "file": "auth/session.py",
            "code": "create session",
            "similarity_score": 0.80
        }
    ]

    bm25_results = [
        {
            "evidence_id": "B",
            "bm25_score": 8.5,
            "rrf_score": 0.016
        },
        {
            "evidence_id": "A",
            "bm25_score": 7.2,
            "rrf_score": 0.015
        }
    ]

    with patch("rag_engine.collection") as mock_collection, \
         patch("rag_engine.retrieve_evidence", return_value=semantic_results), \
         patch("rag_engine.retrieve_bm25_evidence", return_value=bm25_results):

        mock_collection.get.return_value = {
            "ids": ["A", "B"]
        }

        result = retrieve_hybrid_evidence(
            "user login",
            top_k=1,
            min_similarity=0.30,
            project_id="test-project"
        )

    assert len(result) == 1
    assert result[0]["evidence_id"] == "A"
    assert result[0]["retrieval_method"] == "hybrid"
    assert result[0]["semantic_similarity_score"] == 0.85
    assert result[0]["bm25_score"] == 7.2
    assert result[0]["hybrid_rrf_score"] > 0


def test_payment_intent_is_not_misclassified_as_event_registration():
    assert detect_requirement_intent(
        "Users must be able to pay event registration fees using credit cards."
    ) == "payment"


def test_email_confirmation_intent_is_detected_before_event_registration():
    assert detect_requirement_intent(
        "The system must generate and record email confirmations after event registration."
    ) == "email_confirmation"


def test_event_registration_intent_remains_correct():
    assert detect_requirement_intent(
        "Students must be able to register for events."
    ) == "event_registration"


def test_sms_notification_is_not_misclassified_as_event_registration():
    assert detect_requirement_intent(
        "The system must send SMS notifications for event registrations."
    ) == "notification"
