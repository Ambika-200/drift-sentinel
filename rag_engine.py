from sentence_transformers import SentenceTransformer, util
import chromadb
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
# 7. REQUIREMENT-AWARE QUERY EXPANSION
# ============================================================

def build_retrieval_queries(query: str) -> list[str]:

    query_lower = query.lower()
    expanded_queries = [query]

    if any(term in query_lower for term in [
        "register an account",
        "register a new account",
        "register new account",
        "account registration",
        "create account",
        "create an account",
        "user registration"
    ]):

        expanded_queries.append(
            query + " user creation validate email password "
            "hash password insert users database save user"
        )

    elif any(term in query_lower for term in [
        "login",
        "log in",
        "sign in",
        "authenticate",
        "authentication"
    ]):

        expanded_queries.append(
            query + " authenticate user verify credentials "
            "check password bcrypt checkpw database query"
        )

    elif any(term in query_lower for term in [
        "event registration",
        "register for an event",
        "register for events",
        "register in an event"
    ]):

        expanded_queries.append(
            query + " check event student role insert into "
            "registrations duplicate registration database"
        )

    elif any(term in query_lower for term in [
        "email confirmation",
        "confirmation email",
        "email notification"
    ]):

        expanded_queries.append(
            query + " send email SMTP email service "
            "email message delivery notification"
        )

    elif any(term in query_lower for term in [
        "registered participants",
        "view participants",
        "view registered users",
        "event participants"
    ]):

        expanded_queries.append(
            query + " SELECT FROM registrations JOIN events "
            "fetchall participants list registered users"
        )

    elif any(term in query_lower for term in [
        "password reset",
        "reset password",
        "forgotten password",
        "forgot password"
    ]):

        expanded_queries.append(
            query + " generate reset token verify token "
            "password expiry hash new password update database"
        )

    return expanded_queries


# ============================================================
# 8. SEMANTIC EVIDENCE RETRIEVAL
# ============================================================



def retrieve_evidence(
    query: str,
    top_k: int = 3,
    min_similarity: float = 0.38,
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

        # If there is no expanded query, use the original score.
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

        combined_score = max(0.0, combined_score)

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

        if combined_score >= min_similarity:

            ranked_evidence.append(evidence)

    ranked_evidence.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return ranked_evidence[:top_k]



# ============================================================
# 9. EVIDENCE VERIFICATION V2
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
        if line.strip() and not line.strip().startswith("#")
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

        if not is_structural and not is_placeholder:
            meaningful_statements.append(line)

    if not meaningful_statements:

        add_check(
            "Meaningful implementation logic",
            False,
            "Only structural, placeholder, or output statements were found.",
            "Add executable implementation logic."
        )

        return result(
            "Insufficient Evidence",
            "The retrieved code contains only structural, placeholder, or output statements.",
            "No meaningful implementation logic was identified."
        )

    add_check(
        "Meaningful implementation logic",
        True,
        "Executable code beyond basic placeholders was identified."
    )

    if not requirement:

        return result(
            "Potential Evidence",
            "Meaningful implementation logic was identified, but functionality requires validation.",
            "The retrieved code contains executable implementation logic."
        )

    requirement_text = requirement.lower()
    code_text = "\n".join(lines).lower()

    executable_lines = [
        line for line in lines
        if not re.search(
            r'^(async\s+)?def\s+\w+\s*\(',
            line,
            re.IGNORECASE
        )
        and not re.search(
            r'^(export\s+)?(async\s+)?function\s+\w+\s*\(',
            line,
            re.IGNORECASE
        )
        and not re.search(
            r'^(public|private|protected|static|final|void|int|boolean|String|double|float)\s+\w+\s*\([^;]*\)\s*\{?\s*$',
            line
        )
    ]

    executable_code = "\n".join(executable_lines).lower()

    # --------------------------------------------------------
    # 1. LOGIN VERIFICATION
    # --------------------------------------------------------

    login_keywords = [
        "login",
        "log in",
        "authenticate",
        "authentication",
        "sign in"
    ]

    is_login_requirement = any(
        keyword in requirement_text
        for keyword in login_keywords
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
            (
                "Password or credential verification logic was identified."
                if has_authentication
                else "No credential verification operation was identified."
            ),
            "Add password or credential verification logic."
        )

    # --------------------------------------------------------
    # 2. ACCOUNT REGISTRATION VERIFICATION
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

    is_account_registration = any(
        keyword in requirement_text
        for keyword in account_registration_keywords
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
            (
                "A validation operation was identified."
                if has_validation
                else (
                    "Validation appears to return success unconditionally."
                    if has_fake_validation
                    else "No registration validation operation was identified."
                )
            ),
            "Add meaningful validation for registration details."
        )

        add_check(
            "Account persistence",
            has_persistence,
            (
                "A database or persistence operation was identified."
                if has_persistence
                else "No account storage operation was identified."
            ),
            "Add an operation that saves the new account."
        )

    # --------------------------------------------------------
    # 3. EVENT REGISTRATION VERIFICATION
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

    is_event_registration = any(
        keyword in requirement_text
        for keyword in event_registration_keywords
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
            (
                "Event or user validation logic was identified."
                if has_event_validation
                else "Event or user validation was not identified."
            ),
            "Check that the user and event are valid before registration."
        )

        add_check(
            "Event registration storage",
            has_event_persistence,
            (
                "An event registration storage operation was identified."
                if has_event_persistence
                else "No event registration storage operation was identified."
            ),
            "Add an operation that stores the event registration."
        )

    # --------------------------------------------------------
    # 4. EMAIL CONFIRMATION VERIFICATION
    # --------------------------------------------------------

    email_confirmation_keywords = [
        "email confirmation",
        "email notification",
        "confirmation email",
        "send confirmation email",
        "email after registration",
        "email confirmation after registration"
    ]

    is_email_confirmation = any(
        keyword in requirement_text
        for keyword in email_confirmation_keywords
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
            (
                "An email delivery operation was identified."
                if actual_delivery
                else (
                    "Email output appears to be simulated."
                    if has_simulated_email
                    else "No actual email delivery operation was identified."
                )
            ),
            "Implement actual email delivery instead of only printing or recording an email."
        )

    # --------------------------------------------------------
    # 5. ADMIN PARTICIPANT VIEWING VERIFICATION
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

    is_participant_view = any(
        keyword in requirement_text
        for keyword in participant_view_keywords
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
            (
                "A query involving event registrations was identified."
                if has_participant_query
                else "No participant retrieval query was identified."
            ),
            "Add a query that retrieves registered participants."
        )

        add_check(
            "Participant result handling",
            has_participant_result,
            (
                "Retrieved participant results are handled."
                if has_participant_result
                else "Participant query result handling was not identified."
            ),
            "Fetch and return the participant records."
        )

    # --------------------------------------------------------
    # 6. DELETION VERIFICATION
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
            (
                "An actual deletion operation was identified."
                if has_deletion
                else "No deletion operation was identified."
            ),
            "Add an operation that deletes or removes the requested data."
        )

    # --------------------------------------------------------
    # 7. PAYMENT VERIFICATION
    # --------------------------------------------------------

    payment_keywords = [
        "payment",
        "payments",
        "pay online",
        "checkout",
        "transaction",
        "billing"
    ]

    is_payment_requirement = any(
        keyword in requirement_text
        for keyword in payment_keywords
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
            for line in executable_lines
            for pattern in payment_result_patterns
        )

        add_check(
            "Payment processing operation",
            has_payment_operation,
            (
                "A payment-processing operation was identified."
                if has_payment_operation
                else "No payment gateway or processing operation was identified."
            ),
            "Add a payment gateway or payment-processing operation."
        )

        add_check(
            "Payment result handling",
            handles_payment_result,
            (
                "The payment operation result is captured or returned."
                if handles_payment_result
                else "The payment operation result was not identified as handled."
            ),
            "Capture and handle the result of the payment operation."
        )

    # --------------------------------------------------------
    # 8. FINAL CLASSIFICATION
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
# 10. RETRIEVE EVIDENCE FOR MULTIPLE REQUIREMENTS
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

        # Verify each evidence chunk individually
        for evidence_item in evidence:

            verification = verify_evidence(
                evidence_item,
                requirement=description
            )

            evidence_item["verification"] = verification

        # Combine all retrieved code chunks
        combined_code = "\n\n".join(
            item.get("code", "")
            for item in evidence
        )

        combined_evidence = {
            "file": "Combined retrieved evidence",
            "code": combined_code
        }

        # Verify all retrieved chunks together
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