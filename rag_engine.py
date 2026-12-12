
from sentence_transformers import SentenceTransformer, util
import chromadb
from rank_bm25 import BM25Okapi
import re


# ============================================================
# 1. EMBEDDING MODEL
# ============================================================

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_embedding_model = None


def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(MODEL_NAME)

    return _embedding_model


def generate_embedding(text: str) -> list[float]:

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text cannot be empty.")

    return get_embedding_model().encode(text).tolist()


def calculate_similarity(text1: str, text2: str) -> float:

    if not isinstance(text1, str) or not text1.strip():
        raise ValueError("First text cannot be empty.")

    if not isinstance(text2, str) or not text2.strip():
        raise ValueError("Second text cannot be empty.")

    model = get_embedding_model()

    embeddings = model.encode(
        [text1, text2],
        convert_to_tensor=True
    )

    return util.cos_sim(
        embeddings[0],
        embeddings[1]
    ).item()


# ============================================================
# 2. CHROMADB INITIALIZATION
# ============================================================

chroma_client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="drift_sentinel_evidence",
    metadata={"hnsw:space": "cosine"}
)


# ============================================================
# 3. STORE INDIVIDUAL EVIDENCE
# ============================================================

def store_evidence(
    evidence_id: str,
    text: str,
    metadata: dict,
    project_id: str = "default"
):

    embedding = generate_embedding(text)

    evidence_metadata = {
        **metadata,
        "project_id": project_id
    }

    collection.upsert(
        ids=[evidence_id],
        documents=[text],
        embeddings=[embedding],
        metadatas=[evidence_metadata]
    )

    return "Evidence stored successfully!"


# ============================================================
# 4. SOURCE CODE CHUNKING
# ============================================================

def chunk_source_code(
    code: str,
    chunk_size: int = 40,
    overlap: int = 10
) -> list[dict]:

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")

    lines = code.splitlines()
    chunks = []
    start = 0

    while start < len(lines):

        end = min(start + chunk_size, len(lines))
        chunk_text = "\n".join(lines[start:end])

        if chunk_text.strip():
            chunks.append({
                "text": chunk_text,
                "start_line": start + 1,
                "end_line": end
            })

        if end == len(lines):
            break

        start = end - overlap

    return chunks


# ============================================================
# 5. STORE SOURCE FILE IN VECTOR DATABASE
# ============================================================

def store_source_file(
    file_path: str,
    code: str,
    language: str = "Unknown",
    chunk_size: int = 40,
    overlap: int = 10,
    project_id: str = "default"
):

    chunks = chunk_source_code(
        code=code,
        chunk_size=chunk_size,
        overlap=overlap
    )

    collection.delete(
        where={
            "$and": [
                {"project_id": project_id},
                {"file": file_path}
            ]
        }
    )

    if not chunks:
        return 0

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    model = get_embedding_model()

    for index, chunk in enumerate(chunks):

        evidence_id = (
            f"{project_id}:{file_path}-chunk-{index + 1}"
        )

        embedding = model.encode(chunk["text"])

        ids.append(evidence_id)
        documents.append(chunk["text"])
        embeddings.append(embedding.tolist())

        metadatas.append({
            "project_id": project_id,
            "file": file_path,
            "language": language,
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"]
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


# ============================================================
# 6. INGEST PROJECT FILES
# ============================================================

def ingest_project_files(
    source_files: list[dict],
    project_id: str = "default"
):

    collection.delete(
        where={"project_id": project_id}
    )

    total_chunks = 0
    file_results = []

    for source_file in source_files:

        chunks_stored = store_source_file(
            file_path=source_file["file"],
            code=source_file["code"],
            language=source_file.get("language", "Unknown"),
            project_id=project_id
        )

        total_chunks += chunks_stored

        file_results.append({
            "file": source_file["file"],
            "language": source_file.get("language", "Unknown"),
            "chunks_stored": chunks_stored
        })

    return {
        "project_id": project_id,
        "total_files": len(source_files),
        "total_chunks": total_chunks,
        "file_results": file_results
    }


# ============================================================
# 7. REQUIREMENT INTENT DETECTION
# ============================================================

def detect_requirement_intent(query: str) -> str:

    text = query.lower()

    # OTP must be detected before generic authentication.
    otp_patterns = [
        r"\botp\b",
        r"one[- ]time password",
        r"one[- ]time code",
        r"one[- ]time passcode",
        r"\b2fa\b",
        r"two[- ]factor authentication",
        r"\btotp\b"
    ]

    if any(re.search(pattern, text) for pattern in otp_patterns):
        return "otp"

    change_password_patterns = [
        r"\bchange password\b",
        r"\bchange their password\b",
        r"\bupdate password\b",
        r"\bupdate their password\b",
        r"\bmodify password\b",
        r"\bmodify their password\b",
        r"\bcurrent password\b",
        r"\bold password\b"
    ]

    if any(
        re.search(pattern, text)
        for pattern in change_password_patterns
    ):
        return "change_password"

    password_reset_patterns = [
        "password reset",
        "reset password",
        "forgotten password",
        "forgot password",
        "forgotten their password"
    ]

    if any(term in text for term in password_reset_patterns):
        return "password_reset"

    registration_patterns = [
        "register an account",
        "register a new account",
        "register new account",
        "account registration",
        "create account",
        "create an account",
        "user registration"
    ]

    if any(term in text for term in registration_patterns):
        return "account_registration"

    if any(term in text for term in [
        "email confirmation",
        "confirmation email",
        "email notification"
    ]):
        return "email_confirmation"

    if any(term in text for term in [
        "registered participants",
        "view participants",
        "view registered users",
        "event participants"
    ]):
        return "participant_view"

    if any(term in text for term in [
        "login",
        "log in",
        "sign in",
        "authenticate",
        "authentication"
    ]):
        return "login"

    if any(term in text for term in [
        "payment",
        "payments",
        "pay",
        "paying",
        "checkout",
        "transaction",
        "billing",
        "credit card",
        "registration fee"
    ]):
        return "payment"

    if any(term in text for term in [
        "sms",
        "text message",
        "text notification",
        "push notification",
        "send notifications"
    ]):
        return "notification"

    event_registration_patterns = [
        "event registration",
        "register for an event",
        "register for events",
        "register in an event"
    ]

    if any(term in text for term in event_registration_patterns):
        return "event_registration"

    return "general"


# ============================================================
# 8. REQUIREMENT-AWARE QUERY EXPANSION
# ============================================================

def build_retrieval_queries(query: str) -> list[str]:

    intent = detect_requirement_intent(query)

    expanded_queries = [query]

    expansions = {

        "otp": (
            "generate random one-time verification code "
            "create OTP store code securely "
            "code expiration expiry verify submitted code "
            "invalidate used code"
        ),

        "change_password": (
            "authenticated user verify current existing password "
            "check old password hash new password "
            "update stored password hash in database "
            "change password while logged in"
        ),

        "password_reset": (
            "generate password reset token verify recovery token "
            "token expiration expiry hash new password "
            "update password in database"
        ),

        "account_registration": (
            "user creation validate email password "
            "hash password insert users database save user"
        ),

        "login": (
            "authenticate user verify credentials "
            "check password bcrypt checkpw database query"
        ),

        "event_registration": (
            "check event student role insert into "
            "registrations duplicate registration database"
        ),

        "email_confirmation": (
            "send email SMTP email service "
            "email message delivery notification"
        ),

        "participant_view": (
            "SELECT FROM registrations JOIN events "
            "fetchall participants list registered users"
        ),

        "payment": (
            "payment gateway process transaction "
            "payment intent charge capture payment result"
        )
    }

    expansion = expansions.get(intent)

    if expansion:
        expanded_queries.append(query + " " + expansion)

    return expanded_queries


# ============================================================
# 9. FEATURE-AWARE RETRIEVAL ADJUSTMENT
# ============================================================

def adjust_score_for_intent(
    intent: str,
    file_path: str,
    code: str,
    score: float
) -> float:

    path = (file_path or "").lower()
    content = (code or "").lower()

    if intent == "otp":

        otp_indicators = [
            "otp",
            "one_time",
            "one-time",
            "totp",
            "verification_code",
            "verification code",
            "generate_otp",
            "verify_otp",
            "otp_expiry",
            "otp_expiration"
        ]

        has_otp_evidence = any(
            term in path or term in content
            for term in otp_indicators
        )

        if not has_otp_evidence:
            score -= 0.25

    elif intent == "change_password":

        current_password_indicators = [
            "current_password",
            "current password",
            "old_password",
            "old password",
            "verify_current_password",
            "check_current_password",
            "change_password",
            "update_password"
        ]

        password_update_indicators = [
            "update_password",
            "change_password",
            "password_hash",
            "new_password",
            "update users",
            "update user"
        ]

        has_current_password_check = any(
            term in content
            for term in current_password_indicators
        )

        has_password_update = any(
            term in content
            for term in password_update_indicators
        )

        # A password-reset file is not automatically a
        # change-password implementation.
        if not (
            has_current_password_check
            and has_password_update
        ):
            score -= 0.25

    elif intent == "password_reset":

        reset_indicators = [
            "reset_token",
            "reset token",
            "password_reset",
            "password reset",
            "forgot_password",
            "forgot password",
            "token_expiry",
            "token expiration"
        ]

        if not any(
            term in path or term in content
            for term in reset_indicators
        ):
            score -= 0.12

    return max(0.0, score)


# ============================================================

# ============================================================
# HYBRID RETRIEVAL HELPERS
# ============================================================

def tokenize_code(text: str) -> list[str]:
    """Tokenize source code while preserving technical identifiers."""

    if not isinstance(text, str):
        return []

    raw_tokens = re.findall(
        r"[A-Za-z_][A-Za-z0-9_]*|\d+",
        text
    )

    processed_tokens = []

    for raw_token in raw_tokens:

        processed_tokens.append(raw_token.lower())

        if "_" in raw_token:

            processed_tokens.extend(
                part.lower()
                for part in raw_token.split("_")
                if part
            )

        else:

            camel_parts = re.findall(
                r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)|\d+",
                raw_token
            )

            processed_tokens.extend(
                part.lower()
                for part in camel_parts
                if part.lower() != raw_token.lower()
            )

    return list(dict.fromkeys(processed_tokens))


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 60
) -> dict[str, float]:

    if k <= 0:
        raise ValueError("RRF constant must be positive.")

    fused_scores = {}

    for ranked_list in ranked_lists:

        seen = set()

        for rank, evidence_id in enumerate(ranked_list, start=1):

            if evidence_id in seen:
                continue

            seen.add(evidence_id)

            fused_scores[evidence_id] = (
                fused_scores.get(evidence_id, 0.0)
                + 1.0 / (k + rank)
            )

    return fused_scores


# 10. SEMANTIC EVIDENCE RETRIEVAL
# ============================================================

def retrieve_evidence(
    query: str,
    top_k: int = 3,
    min_similarity: float = 0.30,
    project_id: str = "default"
):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    if not 0 <= min_similarity <= 1:
        raise ValueError("min_similarity must be between 0 and 1.")

    project_records = collection.get(
        where={"project_id": project_id}
    )

    total_records = len(project_records["ids"])

    if total_records == 0:
        return []

    search_queries = build_retrieval_queries(query)
    intent = detect_requirement_intent(query)

    candidate_count = min(top_k * 4, total_records)

    evidence_map = {}

    for query_index, search_query in enumerate(search_queries):

        query_embedding = generate_embedding(search_query)

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=candidate_count,
            where={"project_id": project_id}
        )

        for i in range(len(results["ids"][0])):

            evidence_id = results["ids"][0][i]

            similarity = 1 - results["distances"][0][i]

            metadata = results["metadatas"][0][i] or {}

            evidence = evidence_map.setdefault(
                evidence_id,
                {
                    "evidence_id": evidence_id,
                    "file": metadata.get("file"),
                    "language": metadata.get("language"),
                    "requirement_id": metadata.get("requirement_id"),
                    "start_line": metadata.get("start_line"),
                    "end_line": metadata.get("end_line"),
                    "code": results["documents"][0][i],
                    "original_similarity": 0.0,
                    "expanded_similarity": 0.0
                }
            )

            if query_index == 0:

                evidence["original_similarity"] = max(
                    evidence["original_similarity"],
                    similarity
                )

            else:

                evidence["expanded_similarity"] = max(
                    evidence["expanded_similarity"],
                    similarity
                )

    ranked_evidence = []

    for evidence in evidence_map.values():

        original_score = evidence["original_similarity"]
        expanded_score = evidence["expanded_similarity"]

        if len(search_queries) == 1:

            combined_score = original_score

        else:

            combined_score = (
                0.70 * original_score
                + 0.30 * expanded_score
            )

        file_path = (evidence.get("file") or "").lower()

        is_test_file = bool(
            re.search(
                r'(^|[/\\])test(s)?([/\\]|_)'
                r'|(^|[/\\])test_[^/\\]+'
                r'|(^|[/\\])[^/\\]+_test\.[^.]+',
                file_path
            )
        )

        if is_test_file:
            combined_score -= 0.06

        combined_score = adjust_score_for_intent(
            intent=intent,
            file_path=file_path,
            code=evidence.get("code", ""),
            score=combined_score
        )

        evidence["similarity_score"] = round(
            combined_score, 4
        )

        evidence["original_similarity"] = round(
            original_score, 4
        )

        evidence["expanded_similarity"] = round(
            expanded_score, 4
        )

        evidence["is_test_file"] = is_test_file
        evidence["detected_intent"] = intent

        if combined_score >= min_similarity:
            ranked_evidence.append(evidence)

    ranked_evidence.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return ranked_evidence[:top_k]


# ============================================================


# ============================================================
# BM25 KEYWORD EVIDENCE RETRIEVAL
# ============================================================

def retrieve_bm25_evidence(
    query: str,
    top_k: int = 3,
    project_id: str = "default"
) -> list[dict]:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    records = collection.get(
        where={"project_id": project_id},
        include=["documents", "metadatas"]
    )

    if not records["ids"]:
        return []

    corpus = []
    evidence_map = {}

    for index, evidence_id in enumerate(records["ids"]):

        document = records["documents"][index] or ""
        tokens = tokenize_code(document)

        if not tokens:
            continue

        corpus.append(tokens)

        metadata = records["metadatas"][index] or {}

        evidence_map[evidence_id] = {
            "evidence_id": evidence_id,
            "file": metadata.get("file"),
            "language": metadata.get("language"),
            "requirement_id": metadata.get("requirement_id"),
            "start_line": metadata.get("start_line"),
            "end_line": metadata.get("end_line"),
            "code": document
        }

    if not corpus:
        return []

    corpus_ids = list(evidence_map.keys())

    bm25 = BM25Okapi(corpus)

    search_queries = build_retrieval_queries(query)

    ranked_lists = []
    bm25_scores = {}

    for search_query in search_queries:

        query_tokens = tokenize_code(search_query)

        if not query_tokens:
            continue

        scores = bm25.get_scores(query_tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda index: scores[index],
            reverse=True
        )

        ranked_ids = []

        for index in ranked_indices:

            score = float(scores[index])

            if score <= 0:
                continue

            evidence_id = corpus_ids[index]

            ranked_ids.append(evidence_id)

            bm25_scores[evidence_id] = max(
                bm25_scores.get(evidence_id, 0.0),
                score
            )

        ranked_lists.append(ranked_ids)

    if not ranked_lists:
        return []

    fused_scores = reciprocal_rank_fusion(ranked_lists)

    ranked_ids = sorted(
        fused_scores,
        key=lambda evidence_id: fused_scores[evidence_id],
        reverse=True
    )

    results = []

    for evidence_id in ranked_ids[:top_k]:

        evidence = evidence_map[evidence_id].copy()

        evidence["bm25_score"] = round(
            bm25_scores[evidence_id], 4
        )

        evidence["rrf_score"] = round(
            fused_scores[evidence_id], 6
        )

        results.append(evidence)

    return results

# ============================================================
# HYBRID SEMANTIC + BM25 EVIDENCE RETRIEVAL
# ============================================================

def retrieve_hybrid_evidence(
    query: str,
    top_k: int = 3,
    min_similarity: float = 0.30,
    project_id: str = "default"
) -> list[dict]:

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    if not 0 <= min_similarity <= 1:
        raise ValueError("min_similarity must be between 0 and 1.")

    project_records = collection.get(
        where={"project_id": project_id}
    )

    total_records = len(project_records["ids"])

    if total_records == 0:
        return []

    semantic_results = retrieve_evidence(
        query=query,
        top_k=total_records,
        min_similarity=0.0,
        project_id=project_id
    )

    bm25_results = retrieve_bm25_evidence(
        query=query,
        top_k=total_records,
        project_id=project_id
    )

    semantic_map = {
        item["evidence_id"]: item
        for item in semantic_results
    }

    bm25_map = {
        item["evidence_id"]: item
        for item in bm25_results
    }

    semantic_ranked_ids = [
        item["evidence_id"]
        for item in semantic_results
    ]

    bm25_ranked_ids = [
        item["evidence_id"]
        for item in bm25_results
    ]

    fused_scores = reciprocal_rank_fusion([
        semantic_ranked_ids,
        bm25_ranked_ids
    ])

    ranked_ids = sorted(
        fused_scores,
        key=lambda evidence_id: fused_scores[evidence_id],
        reverse=True
    )

    results = []

    for evidence_id in ranked_ids:

        semantic_evidence = semantic_map.get(evidence_id)

        if semantic_evidence is None:
            continue

        semantic_score = semantic_evidence["similarity_score"]

        # Semantic relevance gate protects against unsupported matches.
        if semantic_score < min_similarity:
            continue

        evidence = semantic_evidence.copy()

        bm25_evidence = bm25_map.get(evidence_id, {})

        evidence["semantic_similarity_score"] = semantic_score

        evidence["bm25_score"] = bm25_evidence.get(
            "bm25_score", 0.0
        )

        evidence["bm25_rrf_score"] = bm25_evidence.get(
            "rrf_score", 0.0
        )

        evidence["hybrid_rrf_score"] = round(
            fused_scores[evidence_id], 6
        )

        evidence["retrieval_method"] = "hybrid"

        results.append(evidence)

        if len(results) >= top_k:
            break

    return results


# 11. EVIDENCE VERIFICATION
# ============================================================

def verify_evidence(
    evidence: dict,
    requirement: str | None = None
) -> dict:

    code = evidence.get("code", "").strip()

    checks = []
    passed_checks = []
    missing_checks = []

    def add_check(name, passed, details, missing_detail=None):

        check = {
            "name": name,
            "status": "Passed" if passed else "Failed",
            "details": details
        }

        checks.append(check)

        if passed:
            passed_checks.append(name)
        else:
            missing_checks.append({
                "name": name,
                "details": missing_detail or details
            })

    def result(classification, reason, summary):

        return {
            "classification": classification,
            "reason": reason,
            "evidence_summary": summary,
            "checks": checks,
            "passed_checks": passed_checks,
            "missing_checks": missing_checks,
            "total_checks": len(checks),
            "passed_count": len(passed_checks),
            "failed_count": len(missing_checks)
        }

    if not code:

        return result(
            "Insufficient Evidence",
            "No source code was retrieved.",
            "No implementation evidence was available to assess."
        )

    lines = [
        line.strip()
        for line in code.splitlines()
        if line.strip()
        and not line.strip().startswith("#")
        and not line.strip().startswith("//")
    ]

    structural_patterns = [
        r'^(async\s+)?def\s+\w+.*:\s*$',
        r'^class\s+\w+.*:\s*$',
        r'^(export\s+)?(async\s+)?function\s+\w+.*\{?\s*$'
    ]

    placeholder_patterns = [
        r'^return\s+["\'][^"\']*["\']\s*;?$',
        r'^return\s+True\s*;?$',
        r'^return\s+False\s*;?$',
        r'^return\s+(None|null|undefined)\s*;?$',
        r'^print\s*\(.*\)\s*;?$',
        r'^console\.log\s*\(.*\)\s*;?$',
        r'^System\.out\.println\s*\(.*\)\s*;?$',
        r'^System\.out\.print\s*\(.*\)\s*;?$',
        r'^pass\s*$',
        r'^raise\s+NotImplementedError'
    ]

    ignored_patterns = [
        r'^\s*import\s+',
        r'^\s*from\s+[\w.]+\s+import\s+',
        r'^\s*#',
        r'^\s*//',
        r'^\s*/\*',
        r'^\s*\*',
        r'^\s*"""',
        r"^\s*'''"
    ]

    meaningful_statements = []

    for line in lines:

        is_structural = any(
            re.search(pattern, line, re.IGNORECASE)
            for pattern in structural_patterns
        )

        is_placeholder = any(
            re.search(pattern, line, re.IGNORECASE)
            for pattern in placeholder_patterns
        )

        is_ignored = any(
            re.search(pattern, line, re.IGNORECASE)
            for pattern in ignored_patterns
        )

        if not is_structural and not is_placeholder and not is_ignored:
            meaningful_statements.append(line)

    if not meaningful_statements:

        add_check(
            "Meaningful implementation logic",
            False,
            "Only imports, structural declarations, comments, or placeholders were found.",
            "Add executable implementation logic."
        )

        return result(
            "Insufficient Evidence",
            "The retrieved code does not contain meaningful implementation logic.",
            "No meaningful implementation logic was identified."
        )

    add_check(
        "Meaningful implementation logic",
        True,
        "Executable statements beyond imports and basic placeholders were identified."
    )

    if not requirement:

        return result(
            "Potential Evidence",
            "Meaningful implementation logic was identified, but functionality requires validation.",
            "The retrieved code contains executable implementation logic."
        )

    requirement_text = requirement.lower()
    code_text = "\n".join(lines).lower()
    executable_code = "\n".join(meaningful_statements).lower()

    # --------------------------------------------------------
    # 1. OTP VERIFICATION
    # --------------------------------------------------------

    intent = detect_requirement_intent(requirement)

    if intent == "otp":

        generation_patterns = [
            r'\bsecrets\.(choice|randbelow|token)\w*\s*\(',
            r'\brandom\.(randint|choice|randrange)\s*\(',
            r'\bgenerate_otp\s*\(',
            r'\bcreate_otp\s*\(',
            r'\bsecrets\b'
        ]

        storage_patterns = [
            r'\bset\s*\(',
            r'\binsert\s+into\b',
            r'\bupdate\s+\w+',
            r'\bredis\b',
            r'\botp\s*=',
            r'\bverification_code\s*='
        ]

        expiry_patterns = [
            r'\bexpire\w*\s*\(',
            r'\bexpires_at\b',
            r'\bexpiry\b',
            r'\bexpiration\b',
            r'\btimedelta\b',
            r'\bttl\b',
            r'\btime\.time\s*\('
        ]

        verification_patterns = [
            r'\bverify_otp\s*\(',
            r'\bcheck_otp\s*\(',
            r'\bvalidate_otp\s*\(',
            r'\bverification_code\b',
            r'\botp\s*==',
            r'\bcompare_digest\s*\('
        ]

        has_generation = any(
            re.search(pattern, executable_code)
            for pattern in generation_patterns
        )

        has_storage = any(
            re.search(pattern, executable_code)
            for pattern in storage_patterns
        )

        has_expiry = any(
            re.search(pattern, executable_code)
            for pattern in expiry_patterns
        )

        has_verification = any(
            re.search(pattern, executable_code)
            for pattern in verification_patterns
        )

        add_check(
            "OTP generation",
            has_generation,
            "OTP generation logic was identified." if has_generation
            else "No OTP generation operation was identified.",
            "Generate a unique one-time verification code."
        )

        add_check(
            "OTP storage",
            has_storage,
            "A possible OTP storage operation was identified." if has_storage
            else "No OTP storage operation was identified.",
            "Store the generated verification code securely."
        )

        add_check(
            "OTP expiry",
            has_expiry,
            "An expiry or time-to-live operation was identified." if has_expiry
            else "No OTP expiry operation was identified.",
            "Add an expiry time for the one-time code."
        )

        add_check(
            "OTP verification",
            has_verification,
            "OTP verification logic was identified." if has_verification
            else "No OTP verification operation was identified.",
            "Verify the submitted code against the stored code."
        )

    # --------------------------------------------------------
    # 2. CHANGE-PASSWORD VERIFICATION
    # --------------------------------------------------------

    if intent == "change_password":

        current_password_patterns = [
            r'\bcurrent_password\b',
            r'\bold_password\b',
            r'\bverify_current_password\s*\(',
            r'\bcheck_current_password\s*\(',
            r'\bcheck_password\s*\(',
            r'\bcheckpw\s*\(',
            r'\bverify\s*\(',
            r'\bcompare_digest\s*\('
        ]

        new_password_patterns = [
            r'\bnew_password\b',
            r'\bupdated_password\b',
            r'\bpassword_hash\b',
            r'\bhashpw\s*\(',
            r'\bgenerate_password_hash\s*\(',
            r'\bupdate_password\s*\('
        ]

        persistence_patterns = [
            r'\bupdate\s+\w+',
            r'\.update\s*\(',
            r'\.save\s*\(',
            r'\.commit\s*\(',
            r'\bpassword_hash\s*='
        ]

        has_current_password_check = any(
            re.search(pattern, executable_code)
            for pattern in current_password_patterns
        )

        has_new_password_logic = any(
            re.search(pattern, executable_code)
            for pattern in new_password_patterns
        )

        has_password_persistence = any(
            re.search(pattern, executable_code)
            for pattern in persistence_patterns
        )

        add_check(
            "Current-password verification",
            has_current_password_check,
            "Current-password verification logic was identified." if has_current_password_check
            else "No current-password verification was identified.",
            "Verify the authenticated user's current password."
        )

        add_check(
            "New-password processing",
            has_new_password_logic,
            "New-password processing or hashing was identified." if has_new_password_logic
            else "No new-password processing was identified.",
            "Process and securely hash the new password."
        )

        add_check(
            "Password persistence",
            has_password_persistence,
            "A possible password update operation was identified." if has_password_persistence
            else "No password update operation was identified.",
            "Save the updated password hash to persistent storage."
        )

    # --------------------------------------------------------
    # 3. LOGIN VERIFICATION
    # --------------------------------------------------------

    login_keywords = [
        "login",
        "log in",
        "authenticate",
        "authentication",
        "sign in"
    ]

    is_login_requirement = (
        intent == "login"
        or (
            intent == "general"
            and any(term in requirement_text for term in login_keywords)
        )
    )

    if is_login_requirement:

        authentication_patterns = [
            r'\bverify_credentials\s*\(',
            r'\bverifycredentials\s*\(',
            r'\bcheck_password\s*\(',
            r'\bcheckpassword\s*\(',
            r'\bcompare_digest\s*\(',
            r'\bcomparedigest\s*\(',
            r'\bcheck_credentials\s*\(',
            r'\bcheckcredentials\s*\(',
            r'\bcheckpw\s*\(',
            r'\bcheck_password_hash\s*\(',
            r'\bverify\s*\(',
            r'password\s*(==|!=)'
        ]

        has_authentication = any(
            re.search(pattern, executable_code)
            for pattern in authentication_patterns
        )

        add_check(
            "Credential verification",
            has_authentication,
            "Password or credential verification logic was identified."
            if has_authentication
            else "No credential verification operation was identified.",
            "Add password or credential verification logic."
        )

    # --------------------------------------------------------
    # 4. ACCOUNT REGISTRATION
    # --------------------------------------------------------

    account_registration_keywords = [
        "register a new account",
        "register new account",
        "register an account",
        "account registration",
        "account creation",
        "create account",
        "create an account",
        "user registration",
        "new user registration",
        "register new users",
        "sign up for an account",
        "user signup",
        "user sign up"
    ]

    is_account_registration = (
        intent == "account_registration"
        or any(
            keyword in requirement_text
            for keyword in account_registration_keywords
        )
    )

    if is_account_registration:

        validation_patterns = [
            r'\bvalidate\w*\s*\(',
            r'\bis_valid\s*\(',
            r'\bcheck_required_fields\s*\(',
            r'\bvalidate_email\s*\('
        ]

        persistence_patterns = [
            r'\.\s*(save|insert|create|add|persist|saveandflush|insertone|insertmany|setitem)\s*\(',
            r'\binsert\s+into\b'
        ]

        fake_validation_patterns = [
            r'\bdef\s+validate\w*\s*\([^)]*\)\s*:\s*return\s+(true|1)\b',
            r'\bfunction\s+validate\w*\s*\([^)]*\)\s*\{\s*return\s+(true|1)\s*;?\s*\}',
            r'\bboolean\s+validate\w*\s*\([^)]*\)\s*\{\s*return\s+(true|1)\s*;?\s*\}'
        ]

        has_validation = any(
            re.search(pattern, executable_code)
            for pattern in validation_patterns
        )

        has_persistence = any(
            re.search(pattern, executable_code)
            for pattern in persistence_patterns
        )

        has_fake_validation = any(
            re.search(pattern, code_text)
            for pattern in fake_validation_patterns
        )

        if has_fake_validation:
            has_validation = False

        add_check(
            "Registration validation",
            has_validation,
            "A validation operation was identified."
            if has_validation
            else "No meaningful registration validation was identified.",
            "Add meaningful validation for registration details."
        )

        add_check(
            "Account persistence",
            has_persistence,
            "A database or persistence operation was identified."
            if has_persistence
            else "No account storage operation was identified.",
            "Add an operation that saves the new account."
        )

    # --------------------------------------------------------
    # 5. EVENT REGISTRATION
    # --------------------------------------------------------

    event_registration_keywords = [
        "event registration",
        "register for an event",
        "register for events",
        "register in an event",
        "register for the event",
        "users register for events",
        "user registers for an event"
    ]

    is_event_registration = (
        intent == "event_registration"
        or any(
            keyword in requirement_text
            for keyword in event_registration_keywords
        )
    )

    if is_event_registration:

        event_validation_patterns = [
            r'\bvalidate\w*\s*\(',
            r'\bcheck\w*\s*\(',
            r'\brole\s*==',
            r'\brole\s*!=',
            r'\bif\s+.*event',
            r'\bselect\b'
        ]

        event_persistence_patterns = [
            r'\binsert\s+into\s+registrations\b',
            r'\.\s*(add|insert|save|create)\s*\('
        ]

        has_event_validation = any(
            re.search(pattern, executable_code)
            for pattern in event_validation_patterns
        )

        has_event_persistence = any(
            re.search(pattern, executable_code)
            for pattern in event_persistence_patterns
        )

        add_check(
            "Event and user validation",
            has_event_validation,
            "Event or user validation logic was identified."
            if has_event_validation
            else "Event or user validation was not identified.",
            "Check that the user and event are valid before registration."
        )

        add_check(
            "Event registration storage",
            has_event_persistence,
            "An event registration storage operation was identified."
            if has_event_persistence
            else "No event registration storage operation was identified.",
            "Add an operation that stores the event registration."
        )

    # --------------------------------------------------------
    # 6. EMAIL CONFIRMATION
    # --------------------------------------------------------

    email_confirmation_keywords = [
        "email confirmation",
        "email notification",
        "confirmation email",
        "send confirmation email",
        "email after registration",
        "email confirmation after registration"
    ]

    is_email_confirmation = (
        intent == "email_confirmation"
        or any(
            keyword in requirement_text
            for keyword in email_confirmation_keywords
        )
    )

    if is_email_confirmation:

        email_delivery_patterns = [
            r'\.send_message\s*\(',
            r'\.sendmail\s*\(',
            r'\.send\s*\(',
            r'\.send_email\s*\(',
            r'\.sendemail\s*\(',
            r'\.send_mail\s*\(',
            r'\.sendmailmessage\s*\(',
            r'\bsmtplib\b',
            r'\bemailmessage\b',
            r'\bmessages\.create\s*\('
        ]

        has_email_delivery = any(
            re.search(pattern, executable_code)
            for pattern in email_delivery_patterns
        )

        simulated_email_patterns = [
            r'simulated email',
            r'print\s*\(.*email',
            r'console\.log\s*\(.*email'
        ]

        has_simulated_email = any(
            re.search(pattern, code_text)
            for pattern in simulated_email_patterns
        )

        actual_delivery = (
            has_email_delivery and not has_simulated_email
        )

        add_check(
            "Actual email delivery",
            actual_delivery,
            "An email delivery operation was identified."
            if actual_delivery
            else (
                "Email output appears to be simulated."
                if has_simulated_email
                else "No actual email delivery operation was identified."
            ),
            "Implement actual email delivery instead of only printing or recording an email."
        )

    # --------------------------------------------------------
    # 7. ADMIN PARTICIPANT VIEWING
    # --------------------------------------------------------

    participant_view_keywords = [
        "view registered participants",
        "view registered users",
        "view event participants",
        "view participants",
        "registered participants",
        "list registered participants",
        "admin view registered participants"
    ]

    is_participant_view = (
        intent == "participant_view"
        or any(
            keyword in requirement_text
            for keyword in participant_view_keywords
        )
    )

    if is_participant_view:

        has_participant_query = (
            bool(re.search(r'\bselect\b', executable_code))
            and bool(re.search(r'\bregistrations\b', executable_code))
        )

        has_participant_result = any(
            re.search(pattern, executable_code)
            for pattern in [
                r'\bfetchall\s*\(',
                r'\bfetchone\s*\(',
                r'\.all\s*\(',
                r'\.first\s*\(',
                r'\breturn\s+.*participants',
                r'\bparticipants\s*='
            ]
        )

        add_check(
            "Participant retrieval query",
            has_participant_query,
            "A query involving event registrations was identified."
            if has_participant_query
            else "No participant retrieval query was identified.",
            "Add a query that retrieves registered participants."
        )

        add_check(
            "Participant result handling",
            has_participant_result,
            "Retrieved participant results are handled."
            if has_participant_result
            else "Participant query result handling was not identified.",
            "Fetch and return the participant records."
        )

    # --------------------------------------------------------
    # 8. DELETION
    # --------------------------------------------------------

    deletion_keywords = [
        "delete",
        "deletion",
        "remove",
        "removal",
        "erase"
    ]

    is_deletion_requirement = any(
        keyword in requirement_text
        for keyword in deletion_keywords
    )

    if is_deletion_requirement:

        deletion_patterns = [
            r'\.\s*(delete|deletebyid|remove|removebyid|destroy|deleteone|deletemany|findoneanddelete)\s*\(',
            r'\bdelete\s+from\b',
            r'\bdel\s+\w+',
            r'\bos\.remove\s*\(',
            r'\.unlink\s*\('
        ]

        has_deletion = any(
            re.search(pattern, executable_code)
            for pattern in deletion_patterns
        )

        add_check(
            "Deletion operation",
            has_deletion,
            "An actual deletion operation was identified."
            if has_deletion
            else "No deletion operation was identified.",
            "Add an operation that deletes or removes the requested data."
        )

    # --------------------------------------------------------
    # 9. PAYMENT
    # --------------------------------------------------------

    payment_keywords = [
        "payment",
        "payments",
        "pay online",
        "checkout",
        "transaction",
        "billing"
    ]

    is_payment_requirement = (
        intent == "payment"
        or any(
            keyword in requirement_text
            for keyword in payment_keywords
        )
    )

    if is_payment_requirement:

        payment_operation_pattern = (
            r'\.\s*(createpaymentintent|processpayment|charge|'
            r'capture|authorize|confirmpayment|createcharge|'
            r'createorder)\s*\('
            r'|\b(stripe|razorpay|paypal|braintree|square)\.'
            r'|\b(process_payment|charge_card|capture_payment|'
            r'authorize_payment)\s*\('
        )

        has_payment_operation = bool(
            re.search(payment_operation_pattern, executable_code)
        )

        payment_result_patterns = [
            r'^\w+\s*=\s*(?:stripe|razorpay|paypal|braintree|square)\.\w+\s*\(',
            r'^return\s+(?:stripe|razorpay|paypal|braintree|square)\.\w+\s*\(',
            r'^\w+\s*=\s*(?:process_payment|processpayment|charge_card|capture_payment|authorize_payment)\s*\(',
            r'^return\s+(?:process_payment|processpayment|charge_card|capture_payment|authorize_payment)\s*\('
        ]

        handles_payment_result = any(
            re.search(pattern, line, re.IGNORECASE)
            for line in meaningful_statements
            for pattern in payment_result_patterns
        )

        add_check(
            "Payment processing operation",
            has_payment_operation,
            "A payment-processing operation was identified."
            if has_payment_operation
            else "No payment gateway or processing operation was identified.",
            "Add a payment gateway or payment-processing operation."
        )

        add_check(
            "Payment result handling",
            handles_payment_result,
            "The payment operation result is captured or returned."
            if handles_payment_result
            else "The payment operation result was not identified as handled.",
            "Capture and handle the result of the payment operation."
        )

    # --------------------------------------------------------
    # 10. FINAL CLASSIFICATION
    # --------------------------------------------------------

    if missing_checks:

        missing_names = ", ".join(
            item["name"] for item in missing_checks
        )

        missing_details = "; ".join(
            item["details"] for item in missing_checks
        )

        return result(
            "Insufficient Evidence",
            f"Some implementation checks are missing: {missing_names}. {missing_details}",
            (
                f"{len(passed_checks)} check(s) passed and "
                f"{len(missing_checks)} check(s) need attention."
            )
        )

    return result(
        "Potential Evidence",
        (
            "The retrieved code contains meaningful logic and "
            "the identified implementation checks passed. "
            "Its functionality still requires validation."
        ),
        (
            f"All {len(checks)} identified verification check(s) passed. "
            "This is potential evidence, not proof of correctness."
        )
    )


# ============================================================
# 12. RETRIEVE EVIDENCE FOR MULTIPLE REQUIREMENTS
# ============================================================

def retrieve_for_requirements(
    requirements: list[dict],
    top_k: int = 3,
    project_id: str = "default"
):

    requirement_results = []

    for requirement in requirements:

        requirement_id = requirement["id"]
        description = requirement["description"]

        evidence = retrieve_evidence(
            query=description,
            top_k=top_k,
            project_id=project_id
        )

        # Verify each evidence chunk individually.
        for evidence_item in evidence:

            verification = verify_evidence(
                evidence_item,
                requirement=description
            )

            evidence_item["verification"] = verification

        # Combine retrieved chunks for cross-file assessment.
        combined_code = "\n\n".join(
            item.get("code", "")
            for item in evidence
        )

        combined_evidence = {
            "file": "Combined retrieved evidence",
            "code": combined_code
        }

        combined_verification = verify_evidence(
            combined_evidence,
            requirement=description
        )

        requirement_results.append({
            "requirement_id": requirement_id,
            "requirement": description,
            "retrieved_evidence": evidence,
            "combined_verification": combined_verification
        })

    return requirement_results
