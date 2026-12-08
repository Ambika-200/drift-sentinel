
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

    model = get_embedding_model()

    embedding = model.encode(text)

    return embedding.tolist()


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

    similarity = util.cos_sim(
        embeddings[0],
        embeddings[1]
    )

    return similarity.item()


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
        code,
        chunk_size,
        overlap
    )

    # Delete previous chunks for this file and project only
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
# 6. INGEST ENTIRE PROJECT
# ============================================================

def ingest_project_files(
    source_files: list[dict],
    project_id: str = "default"
):

    # Remove previous evidence belonging to this project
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
# 7. SEMANTIC EVIDENCE RETRIEVAL
# ============================================================

def retrieve_evidence(
    query: str,
    top_k: int = 3,
    min_similarity: float = 0.38,
    project_id: str = "default"
):

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    if not 0 <= min_similarity <= 1:
        raise ValueError("min_similarity must be between 0 and 1.")

    query_embedding = generate_embedding(query)

    project_records = collection.get(
        where={"project_id": project_id}
    )

    total_records = len(project_records["ids"])

    if total_records == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_records),
        where={"project_id": project_id}
    )

    retrieved_evidence = []

    for i in range(len(results["ids"][0])):

        distance = results["distances"][0][i]

        similarity = 1 - distance

        if similarity < min_similarity:
            continue

        metadata = results["metadatas"][0][i]

        evidence = {
            "evidence_id": results["ids"][0][i],
            "file": metadata.get("file"),
            "language": metadata.get("language"),
            "requirement_id": metadata.get("requirement_id"),
            "start_line": metadata.get("start_line"),
            "end_line": metadata.get("end_line"),
            "code": results["documents"][0][i],
            "similarity_score": round(similarity, 4)
        }

        retrieved_evidence.append(evidence)

    return retrieved_evidence


# ============================================================
# 8. EVIDENCE VERIFICATION
# ============================================================



def verify_evidence(
    evidence: dict,
    requirement: str | None = None
) -> dict:

    code = evidence.get("code", "").strip()

    if not code:
        return {
            "classification": "Insufficient Evidence",
            "reason": "No source code was retrieved."
        }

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
            re.search(pattern, line)
            for pattern in structural_patterns
        )

        is_placeholder = any(
            re.search(pattern, line)
            for pattern in placeholder_patterns
        )

        if not is_structural and not is_placeholder:
            meaningful_statements.append(line)

    if not meaningful_statements:
        return {
            "classification": "Insufficient Evidence",
            "reason": (
                "The retrieved code contains only structural, "
                "placeholder, or output statements."
            )
        }

    if requirement:

        requirement_text = requirement.lower()
        code_text = "\n".join(lines).lower()

        # Exclude common function and method declarations
        # when looking for actual operation calls.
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

        # 1. LOGIN VERIFICATION
        login_keywords = [
            "login", "log in", "authenticate",
            "authentication", "sign in"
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

            if not any(
                re.search(pattern, executable_code)
                for pattern in authentication_patterns
            ):
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Login-related code was found, but "
                        "credential verification logic was not identified."
                    )
                }

        
        # 2. REGISTRATION VERIFICATION
        registration_keywords = [
            "register", "registration",
            "sign up", "signup",
            "create account", "account creation"
        ]

        is_registration_requirement = any(
            keyword in requirement_text
            for keyword in registration_keywords
        )

        if is_registration_requirement:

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
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "A validation function was found, but it "
                        "appears to return success unconditionally."
                    )
                }

            if not has_validation or not has_persistence:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Registration-related code was found, but "
                        "validation and account storage operations "
                        "were not both identified."
                    )
                }

        
        
def verify_evidence(
    evidence: dict,
    requirement: str | None = None
) -> dict:

    code = evidence.get("code", "").strip()

    if not code:
        return {
            "classification": "Insufficient Evidence",
            "reason": "No source code was retrieved."
        }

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
            re.search(pattern, line)
            for pattern in structural_patterns
        )

        is_placeholder = any(
            re.search(pattern, line)
            for pattern in placeholder_patterns
        )

        if not is_structural and not is_placeholder:
            meaningful_statements.append(line)

    if not meaningful_statements:
        return {
            "classification": "Insufficient Evidence",
            "reason": (
                "The retrieved code contains only structural, "
                "placeholder, or output statements."
            )
        }

    if requirement:

        requirement_text = requirement.lower()
        code_text = "\n".join(lines).lower()

        # Exclude function and method declarations
        # when checking actual operation calls.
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

        # 1. LOGIN VERIFICATION
        login_keywords = [
            "login", "log in", "authenticate",
            "authentication", "sign in"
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

            if not has_authentication:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Login-related code was found, but "
                        "credential verification logic was not identified."
                    )
                }

        # 2. REGISTRATION VERIFICATION
        registration_keywords = [
            "register", "registration",
            "sign up", "signup",
            "create account", "account creation"
        ]

        is_registration_requirement = any(
            keyword in requirement_text
            for keyword in registration_keywords
        )

        if is_registration_requirement:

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

            # Check full code because function declarations
            # are excluded from executable_code.
            has_fake_validation = any(
                re.search(pattern, code_text)
                for pattern in fake_validation_patterns
            )

            if has_fake_validation:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "A validation function was found, but it "
                        "appears to return success unconditionally."
                    )
                }

            if not has_validation or not has_persistence:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Registration-related code was found, but "
                        "validation and account storage operations "
                        "were not both identified."
                    )
                }

        # 3. DELETION VERIFICATION
        deletion_keywords = [
            "delete", "deletion",
            "remove", "removal", "erase"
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

            has_deletion_operation = any(
                re.search(pattern, executable_code)
                for pattern in deletion_patterns
            )

            if not has_deletion_operation:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Deletion-related code was found, but "
                        "an actual deletion operation was not identified."
                    )
                }

        # 4. PAYMENT VERIFICATION
        payment_keywords = [
            "payment", "payments",
            "pay online", "checkout",
            "transaction", "billing"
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

            has_payment_operation = re.search(
                payment_operation_pattern,
                executable_code
            )

            payment_result_patterns = [
                r'^\w+\s*=\s*(?:stripe|razorpay|paypal|braintree|square)\.\w+\s*\(',
                r'^return\s+(?:stripe|razorpay|paypal|braintree|square)\.\w+\s*\(',
                r'^\w+\s*=\s*(?:process_payment|processpayment|charge_card|capture_payment|authorize_payment)\s*\(',
                r'^return\s+(?:process_payment|processpayment|charge_card|capture_payment|authorize_payment)\s*\('
            ]

            handles_payment_result = any(
                re.search(pattern, line)
                for line in executable_lines
                for pattern in payment_result_patterns
            )

            if not has_payment_operation:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "Payment-processing or gateway operation "
                        "was not identified."
                    )
                }

            if not handles_payment_result:
                return {
                    "classification": "Insufficient Evidence",
                    "reason": (
                        "A payment operation was found, but its "
                        "result was not captured or returned."
                    )
                }

    # FINAL SUCCESS RESPONSE
    # This must remain outside all verification conditions.
    return {
        "classification": "Potential Evidence",
        "reason": (
            "The retrieved code contains meaningful logic, "
            "but its functionality requires validation."
        )
    }

# ============================================================
# 9. RETRIEVE EVIDENCE FOR MULTIPLE REQUIREMENTS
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

        # Verify every retrieved evidence chunk
        for evidence_item in evidence:

            verification = verify_evidence(evidence_item, requirement=description)

            evidence_item["verification"] = verification

        requirement_results.append({
            "requirement_id": requirement_id,
            "requirement": description,
            "retrieved_evidence": evidence
        })

    return requirement_results
