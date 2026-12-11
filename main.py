
from pathlib import Path, PurePosixPath
from io import BytesIO
import re
import zipfile
import hashlib

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware

from rag_engine import (
    ingest_project_files,
    retrieve_for_requirements
)

app = FastAPI(title="Drift Sentinel")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUIREMENT EXTRACTION
# --------------------------------------------------

def extract_requirements(text: str):
    requirements = []

    for line in text.splitlines():
        match = re.match(r"^(REQ-\d+)\s*:\s*(.+)$", line.strip())

        if match:
            requirements.append({
                "id": match.group(1),
                "description": match.group(2)
            })

    return requirements


@app.get("/")
def home():
    return {
        "message": "Drift Sentinel is running!",
        "status": "Under Development"
    }


@app.post("/upload-requirements")
async def upload_requirements(file: UploadFile = File(...)):

    content = await file.read()

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file must be a valid UTF-8 text file."
        )

    requirements = extract_requirements(text)
    issues = check_requirement_quality(requirements)
    format_errors = validate_requirement_format(text)
    analysis = analyze_requirements(requirements)

    return {
        "filename": file.filename,
        "total_requirements": len(requirements),
        "requirements": requirements,
        "total_issues": len(issues),
        "issues": issues,
        "format_errors": format_errors,
        "total_format_errors": len(format_errors),
        "analysis": analysis
    }


# --------------------------------------------------
# REQUIREMENT QUALITY CHECKS
# --------------------------------------------------

def check_requirement_quality(requirements):

    issues = []
    seen_ids = set()
    seen_descriptions = set()

    vague_words = [
        "user-friendly",
        "easy to use",
        "fast",
        "secure",
        "efficient"
    ]

    for req in requirements:

        req_id = req["id"]
        description = req["description"].strip()
        normalized_description = description.lower()

        if req_id in seen_ids:
            issues.append({
                "requirement_id": req_id,
                "issue": "Duplicate requirement ID"
            })
        else:
            seen_ids.add(req_id)

        if normalized_description in seen_descriptions:
            issues.append({
                "requirement_id": req_id,
                "issue": "Duplicate requirement description"
            })
        else:
            seen_descriptions.add(normalized_description)

        for word in vague_words:
            if re.search(
                r"\b" + re.escape(word) + r"\b",
                normalized_description
            ):
                issues.append({
                    "requirement_id": req_id,
                    "issue": f"Potentially vague wording: '{word}'"
                })

    return issues


def validate_requirement_format(text):

    errors = []

    for line_number, line in enumerate(text.splitlines(), start=1):

        line = line.strip()

        if line.startswith("REQ-"):

            match = re.match(r"^REQ-\d+\s*:\s*(.+)$", line)

            if not match:
                errors.append({
                    "line": line_number,
                    "error": "Invalid requirement format or missing description",
                    "content": line
                })

    return errors


# --------------------------------------------------
# REQUIREMENT ANALYSIS
# --------------------------------------------------

def analyze_requirements(requirements):

    analysis = []

    functional_keywords = [
        "register", "log in", "login", "reset", "create",
        "manage", "view", "send", "upload", "download",
        "delete", "update", "search", "display", "allow", "provide"
    ]

    quality_keywords = {
        "Security": [
            "secure", "security", "authentication",
            "authorization", "encryption"
        ],
        "Performance": [
            "performance", "response time", "speed",
            "latency", "within"
        ],
        "Reliability": [
            "reliable", "reliability", "fault-tolerant"
        ],
        "Availability": [
            "availability", "available", "uptime"
        ],
        "Scalability": [
            "scalable", "scalability"
        ]
    }

    vague_words = [
        "fast", "easy", "user-friendly",
        "efficient", "secure", "reliable"
    ]

    for req in requirements:

        description = req["description"].lower()

        is_functional = any(
            re.search(r"\b" + re.escape(word) + r"\b", description)
            for word in functional_keywords
        )

        quality_attributes = []

        for attribute, keywords in quality_keywords.items():
            if any(
                re.search(r"\b" + re.escape(word) + r"\b", description)
                for word in keywords
            ):
                quality_attributes.append(attribute)

        if is_functional:
            req_type = "Functional"
        elif quality_attributes:
            req_type = "Non-Functional"
        else:
            req_type = "Needs Review"

        vague_found = [
            word for word in vague_words
            if re.search(r"\b" + re.escape(word) + r"\b", description)
        ]

        clarity = "Needs Improvement" if vague_found else "Clear"

        has_numeric_value = bool(
            re.search(r"\b\d+(?:\.\d+)?\b", description)
        )

        has_verifiable_condition = any(
            phrase in description
            for phrase in [
                "at least", "at most", "maximum", "minimum",
                "within", "must be", "must allow",
                "must send", "must display"
            ]
        )

        if has_numeric_value and has_verifiable_condition:
            testability = "Measurable"
        elif is_functional:
            testability = "Potentially Testable"
        else:
            testability = "Needs Review"

        if vague_found:
            reason = "The requirement contains vague wording."
            suggestion = (
                "Replace vague wording with specific, measurable "
                "or verifiable conditions."
            )
        elif testability == "Needs Review":
            reason = "The requirement may be difficult to verify."
            suggestion = (
                "Add clear conditions or acceptance criteria "
                "to verify this requirement."
            )
        else:
            reason = "No obvious issue detected by the current rules."
            suggestion = (
                "Review the requirement and define acceptance "
                "criteria before implementation."
            )

        analysis.append({
            "requirement_id": req["id"],
            "type": req_type,
            "quality_attributes": quality_attributes,
            "clarity": clarity,
            "testability": testability,
            "vague_terms_found": vague_found,
            "reason": reason,
            "suggestion": suggestion
        })

    return analysis


# --------------------------------------------------
# SOURCE CODE SCANNING
# --------------------------------------------------

def scan_project_files(project_path):

    project_folder = Path(project_path)

    if not project_folder.exists() or not project_folder.is_dir():
        raise ValueError("Invalid project folder")

    source_files = []

    ignored_folders = {
        "venv", ".venv", "__pycache__", "node_modules",
        ".git", "dist", "build", ".idea", ".vscode"
    }

    language_map = {
        ".py": "Python",
        ".java": "Java",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".cpp": "C++",
        ".c": "C",
        ".h": "C/C++",
        ".hpp": "C++",
        ".cs": "C#",
        ".go": "Go",
        ".php": "PHP",
        ".rb": "Ruby",
        ".swift": "Swift",
        ".kt": "Kotlin"
    }

    for file_path in project_folder.rglob("*"):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in language_map:
            continue

        if any(
            part.lower() in ignored_folders
            for part in file_path.parts
        ):
            continue

        try:
            code = file_path.read_text(encoding="utf-8")

            source_files.append({
                "file": str(file_path.relative_to(project_folder)),
                "language": language_map[file_path.suffix.lower()],
                "code": code
            })

        except (UnicodeDecodeError, OSError):
            continue

    return source_files


# --------------------------------------------------
# ZIP SOURCE CODE SCANNING
# --------------------------------------------------

def scan_uploaded_zip(zip_content: bytes):

    MAX_ARCHIVE_SIZE = 20 * 1024 * 1024
    MAX_FILE_SIZE = 5 * 1024 * 1024
    MAX_TOTAL_SIZE = 100 * 1024 * 1024
    MAX_ARCHIVE_ENTRIES = 2000
    MAX_SOURCE_FILES = 500

    if not zip_content:
        raise ValueError("Uploaded ZIP file is empty")

    if len(zip_content) > MAX_ARCHIVE_SIZE:
        raise ValueError("ZIP archive exceeds the 20 MB limit")

    ignored_folders = {
        "venv", ".venv", "__pycache__", "node_modules",
        ".git", "dist", "build", ".idea", ".vscode"
    }

    language_map = {
        ".py": "Python",
        ".java": "Java",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".cpp": "C++",
        ".c": "C",
        ".h": "C/C++",
        ".hpp": "C++",
        ".cs": "C#",
        ".go": "Go",
        ".php": "PHP",
        ".rb": "Ruby",
        ".swift": "Swift",
        ".kt": "Kotlin"
    }

    source_files = []
    total_size = 0
    seen_paths = set()

    try:
        with zipfile.ZipFile(BytesIO(zip_content), "r") as archive:

            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ValueError("ZIP contains too many entries")

            for info in entries:

                if info.is_dir():
                    continue

                raw_path = info.filename

                if "\x00" in raw_path:
                    raise ValueError("ZIP contains an invalid file path")

                normalized_path = raw_path.replace("\\", "/")
                path = PurePosixPath(normalized_path)

                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or (path.parts and path.parts[0].endswith(":"))
                ):
                    raise ValueError("ZIP contains an unsafe file path")

                if not path.parts:
                    continue

                if info.flag_bits & 0x1:
                    raise ValueError("Encrypted ZIP files are not supported")

                if info.file_size > MAX_FILE_SIZE:
                    raise ValueError("A ZIP file entry exceeds the 5 MB limit")

                total_size += info.file_size

                if total_size > MAX_TOTAL_SIZE:
                    raise ValueError("Total extracted content exceeds 100 MB")

                if (
                    info.file_size > 0
                    and info.file_size / max(info.compress_size, 1) > 200
                ):
                    raise ValueError(
                        "ZIP contains an excessively compressed file"
                    )

                if any(
                    part.lower() in ignored_folders
                    for part in path.parts
                ):
                    continue

                extension = path.suffix.lower()

                if extension not in language_map:
                    continue

                relative_path = path.as_posix()

                if relative_path in seen_paths:
                    raise ValueError("ZIP contains duplicate file paths")

                seen_paths.add(relative_path)

                unix_mode = info.external_attr >> 16

                if (unix_mode & 0o170000) == 0o120000:
                    raise ValueError("ZIP symbolic links are not supported")

                try:
                    code = archive.read(info).decode("utf-8")
                except UnicodeDecodeError:
                    continue

                source_files.append({
                    "file": relative_path,
                    "language": language_map[extension],
                    "code": code
                })

                if len(source_files) > MAX_SOURCE_FILES:
                    raise ValueError(
                        "ZIP contains more than 500 supported source files"
                    )

    except zipfile.BadZipFile:
        raise ValueError("Uploaded file is not a valid ZIP archive")
    except (OSError, RuntimeError, EOFError):
        raise ValueError("Unable to safely read the ZIP archive")

    if not source_files:
        raise ValueError(
            "ZIP does not contain any supported source code files"
        )

    return source_files


# --------------------------------------------------
# RULE-BASED TRACEABILITY
# --------------------------------------------------

def trace_requirements(requirements, source_files):

    trace_results = []

    stop_words = {
        "the", "must", "should", "be", "able", "to",
        "a", "an", "for", "of", "in", "on", "and",
        "system", "users", "user", "admin", "after"
    }

    synonym_map = {
        "registered": "register",
        "registration": "register",
        "registering": "register",
        "created": "create",
        "creating": "create",
        "sent": "send",
        "sending": "send",
        "removed": "delete",
        "deleted": "delete",
        "updated": "update",
        "editing": "edit",
        "modified": "modify",
        "displayed": "display",
        "showing": "show",
        "viewing": "view",
        "participants": "participant",
        "events": "event",
        "accounts": "account",
        "confirmations": "confirmation",
        "management": "manage",
        "managing": "manage"
    }

    context_rules = {
        "register": {
            "event": {"event"},
            "account": {"account", "user"}
        },
        "send": {
            "email": {"email", "mail"},
            "confirmation": {"confirmation", "notify", "notification"}
        },
        "view": {
            "participant": {"participant", "attendee"}
        },
        "show": {
            "participant": {"participant", "attendee"}
        },
        "display": {
            "participant": {"participant", "attendee"}
        },
        "create": {
            "event": {"event"}
        },
        "manage": {
            "event": {"event"}
        }
    }

    def normalize_words(text):

        text = text.lower()
        text = re.sub(r"\blog\s+in\b", "login", text)
        text = re.sub(r"\blog\s+out\b", "logout", text)

        words = re.findall(r"[a-zA-Z]+", text)

        return [
            synonym_map.get(word, word)
            for word in words
        ]

    for req in requirements:

        description = req["description"]
        words = normalize_words(description)

        keywords = [
            word for word in words
            if word not in stop_words and len(word) > 2
        ]

        matched_files = []

        for source in source_files:

            code_words = set(normalize_words(source["code"]))

            matched_keywords = [
                word for word in keywords
                if word in code_words
            ]

            context_valid = True

            for action, contexts in context_rules.items():

                if action not in keywords:
                    continue

                for context, accepted_terms in contexts.items():

                    if context in keywords:
                        if (
                            action not in code_words
                            or not code_words.intersection(accepted_terms)
                        ):
                            context_valid = False
                            break

                if not context_valid:
                    break

            if not matched_keywords or not context_valid:
                continue

            evidence_snippets = []

            for line_number, line in enumerate(
                source["code"].splitlines(),
                start=1
            ):

                line_words = set(normalize_words(line))

                line_matches = [
                    word for word in keywords
                    if word in line_words
                ]

                if line_matches:
                    evidence_snippets.append({
                        "line_number": line_number,
                        "content": line.strip(),
                        "matched_keywords": line_matches
                    })

            matched_files.append({
                "file": source["file"],
                "language": source.get("language", "Unknown"),
                "matched_keywords": matched_keywords,
                "evidence_snippets": evidence_snippets
            })

        status = (
            "Potential Evidence Found"
            if matched_files
            else "No Evidence Found"
        )

        trace_results.append({
            "requirement_id": req["id"],
            "description": description,
            "status": status,
            "matched_files": matched_files
        })

    return trace_results


# --------------------------------------------------
# COMMON RAG ASSESSMENT
# --------------------------------------------------

def build_combined_assessment(requirements, traceability_results, rag_results):

    rule_results_map = {
        result["requirement_id"]: result
        for result in traceability_results
    }

    rag_results_map = {
        result["requirement_id"]: result
        for result in rag_results
    }

    combined_assessment = []

    for requirement in requirements:

        requirement_id = requirement["id"]

        rule_result = rule_results_map.get(requirement_id, {})
        rag_result = rag_results_map.get(requirement_id, {})

        matched_files = rule_result.get("matched_files", [])
        retrieved_evidence = rag_result.get("retrieved_evidence", [])

        combined_verification = rag_result.get(
            "combined_verification", {}
        )

        # IMPORTANT:
        # Use combined verification, not individual chunk verification.
        classification = combined_verification.get("classification")

        if classification == "Potential Evidence":

            assessment = "Potential Implementation Evidence Found"

        elif retrieved_evidence:

            assessment = "Relevant Code Found - Insufficient Evidence"

        elif matched_files:

            assessment = "Keyword Match Only - Requires Validation"

        else:

            assessment = "No Relevant Evidence Found"

        combined_assessment.append({
            "requirement_id": requirement_id,
            "description": requirement["description"],
            "assessment": assessment,
            "rule_based_matches": matched_files,
            "rag_evidence": retrieved_evidence,
            "combined_verification": combined_verification
        })

    return combined_assessment


# --------------------------------------------------
# REQUIREMENT COVERAGE
# --------------------------------------------------

def generate_requirement_coverage(combined_assessment):

    total = len(combined_assessment)

    potential_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] == "Potential Implementation Evidence Found"
    )

    insufficient_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] == "Relevant Code Found - Insufficient Evidence"
    )

    keyword_only_matches = sum(
        1 for item in combined_assessment
        if item["assessment"] == "Keyword Match Only - Requires Validation"
    )

    no_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] == "No Relevant Evidence Found"
    )

    potential_coverage = (
        (potential_evidence / total) * 100
        if total > 0 else 0.0
    )

    return {
        "total_requirements": total,
        "category_counts": {
            "potential_evidence": potential_evidence,
            "insufficient_evidence": insufficient_evidence,
            "keyword_only_matches": keyword_only_matches,
            "no_evidence": no_evidence
        },
        "potential_coverage_percentage": round(potential_coverage, 2)
    }


# --------------------------------------------------
# TRACE PROJECT ENDPOINT
# --------------------------------------------------

@app.post("/trace-project")
async def trace_project_api(
    file: UploadFile = File(...),
    project_path: str = Form(...)
):

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    try:
        source_files = scan_project_files(project_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    normalized_path = str(Path(project_path).resolve()).lower()

    project_id = hashlib.sha256(
        normalized_path.encode("utf-8")
    ).hexdigest()[:16]

    ingestion_result = ingest_project_files(
        source_files,
        project_id=project_id
    )

    rag_results = retrieve_for_requirements(
        requirements,
        top_k=3,
        project_id=project_id
    )

    combined_assessment = build_combined_assessment(
        requirements,
        traceability_results,
        rag_results
    )

    coverage_analysis = generate_requirement_coverage(
        combined_assessment
    )

    return {
        "filename": file.filename,
        "project_id": project_id,
        "total_requirements": len(requirements),
        "total_source_files": len(source_files),
        "ingestion_summary": ingestion_result,
        "rule_based_traceability": traceability_results,
        "rag_analysis": rag_results,
        "combined_assessment": combined_assessment,
        "coverage_analysis": coverage_analysis
    }


# --------------------------------------------------
# TRACE PROJECT ZIP ENDPOINT
# --------------------------------------------------

@app.post("/trace-project-zip")
async def trace_project_zip_api(
    file: UploadFile = File(...),
    project_zip: UploadFile = File(...)
):

    if not file.filename or not file.filename.lower().endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    if not project_zip.filename or not project_zip.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .zip source-code project"
        )

    content = await file.read(2 * 1024 * 1024 + 1)

    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Requirements file exceeds the 2 MB limit"
        )

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    if not requirements:
        raise HTTPException(
            status_code=400,
            detail="No valid requirements found in the uploaded file"
        )

    zip_content = await project_zip.read(20 * 1024 * 1024 + 1)

    try:
        source_files = scan_uploaded_zip(zip_content)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    project_id = hashlib.sha256(zip_content).hexdigest()[:16]

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    ingestion_result = ingest_project_files(
        source_files,
        project_id=project_id
    )

    rag_results = retrieve_for_requirements(
        requirements,
        top_k=3,
        project_id=project_id
    )

    combined_assessment = build_combined_assessment(
        requirements,
        traceability_results,
        rag_results
    )

    coverage_analysis = generate_requirement_coverage(
        combined_assessment
    )

    return {
        "requirements_filename": file.filename,
        "project_filename": project_zip.filename,
        "project_id": project_id,
        "total_requirements": len(requirements),
        "total_source_files": len(source_files),
        "ingestion_summary": ingestion_result,
        "rule_based_traceability": traceability_results,
        "rag_analysis": rag_results,
        "combined_assessment": combined_assessment,
        "coverage_analysis": coverage_analysis
    }


# --------------------------------------------------
# CHANGE IMPACT ANALYSIS
# --------------------------------------------------

def analyze_change_impact(changed_files, traceability_results):

    impacted_requirements = []

    for result in traceability_results:

        for matched_file in result["matched_files"]:

            file_path = matched_file["file"].replace("\\", "/")

            for changed_file in changed_files:

                changed_path = changed_file.replace("\\", "/")

                if file_path == changed_path:
                    impacted_requirements.append({
                        "requirement_id": result["requirement_id"],
                        "description": result["description"],
                        "changed_file": changed_file,
                        "impact": "Direct Impact"
                    })
                    break

    return impacted_requirements


# --------------------------------------------------
# SCOPE CREEP DETECTION
# --------------------------------------------------

def detect_scope_creep(traceability_results, source_files):

    tracked_files = set()

    for result in traceability_results:
        for matched_file in result["matched_files"]:
            tracked_files.add(
                matched_file["file"].replace("\\", "/")
            )

    scope_issues = []

    for source in source_files:

        file_path = source["file"].replace("\\", "/")

        if file_path not in tracked_files:
            scope_issues.append({
                "file": source["file"],
                "status": "Potential Untracked Implementation",
                "reason": (
                    "No requirement is currently linked to this source file."
                )
            })

    return scope_issues


@app.post("/detect-scope-creep")
async def detect_scope_creep_api(
    file: UploadFile = File(...),
    project_path: str = Form(...)
):

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    try:
        source_files = scan_project_files(project_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    scope_issues = detect_scope_creep(
        traceability_results,
        source_files
    )

    return {
        "total_source_files": len(source_files),
        "total_untracked_files": len(scope_issues),
        "scope_issues": scope_issues
    }


# --------------------------------------------------
# RISK PREDICTION
# --------------------------------------------------

def predict_project_risks(
    traceability_results,
    impact_results,
    scope_issues
):

    risks = []

    impacted_ids = {
        result["requirement_id"]
        for result in impact_results
    }

    for result in traceability_results:

        score = 0
        reasons = []

        if result["status"] == "No Evidence Found":
            score += 3
            reasons.append("No implementation evidence found")

        if result["requirement_id"] in impacted_ids:
            score += 2
            reasons.append("Requirement affected by a code change")

        if score >= 3:
            level = "High"
        elif score == 2:
            level = "Medium"
        else:
            level = "Low"

        if score > 0:
            risks.append({
                "requirement_id": result["requirement_id"],
                "risk_score": score,
                "risk_level": level,
                "reasons": reasons
            })

    if scope_issues:
        risks.append({
            "requirement_id": None,
            "risk_score": len(scope_issues) * 2,
            "risk_level": (
                "High" if len(scope_issues) * 2 >= 3
                else "Medium"
            ),
            "reasons": [
                f"{len(scope_issues)} untracked source file(s) found"
            ]
        })

    return risks


@app.post("/predict-risks")
async def predict_risks_api(
    file: UploadFile = File(...),
    project_path: str = Form(...),
    changed_files: str = Form("")
):

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    try:
        source_files = scan_project_files(project_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    changed_file_list = [
        path.strip()
        for path in changed_files.split(",")
        if path.strip()
    ]

    impact_results = analyze_change_impact(
        changed_file_list,
        traceability_results
    )

    scope_issues = detect_scope_creep(
        traceability_results,
        source_files
    )

    risk_results = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    return {
        "total_requirements": len(requirements),
        "total_risks": len(risk_results),
        "risk_results": risk_results
    }


# --------------------------------------------------
# RECOVERY PLAN
# --------------------------------------------------

def generate_recovery_plan(risk_results):

    recovery_plan = []

    for risk in risk_results:

        actions = []

        if risk["requirement_id"] is None:

            actions.append(
                "Review untracked source files and verify whether "
                "they belong to the approved project scope."
            )

        else:

            if "No implementation evidence found" in risk["reasons"]:
                actions.append(
                    "Review this requirement and implement the missing functionality."
                )

            if "Requirement affected by a code change" in risk["reasons"]:
                actions.append(
                    "Review the changed code and run relevant tests."
                )

        if actions:
            recovery_plan.append({
                "requirement_id": risk["requirement_id"],
                "risk_level": risk["risk_level"],
                "recommended_actions": actions
            })

    return recovery_plan


@app.post("/generate-recovery-plan")
async def recovery_plan_api(
    file: UploadFile = File(...),
    project_path: str = Form(...),
    changed_files: str = Form("")
):

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    try:
        source_files = scan_project_files(project_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    changed_file_list = [
        path.strip()
        for path in changed_files.split(",")
        if path.strip()
    ]

    impact_results = analyze_change_impact(
        changed_file_list,
        traceability_results
    )

    scope_issues = detect_scope_creep(
        traceability_results,
        source_files
    )

    risk_results = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    recovery_plan = generate_recovery_plan(risk_results)

    return {
        "total_risks": len(risk_results),
        "total_recovery_actions": sum(
            len(item["recommended_actions"])
            for item in recovery_plan
        ),
        "recovery_plan": recovery_plan
    }


# --------------------------------------------------
# PROJECT ANALYTICS
# --------------------------------------------------

def generate_project_analytics(
    requirements,
    traceability_results,
    risk_results,
    scope_issues,
    recovery_plan,
    total_source_files=0,
    combined_assessment=None
):

    total_requirements = len(requirements)

    implemented = sum(
        1 for result in traceability_results
        if result["status"] == "Potential Evidence Found"
    )

    unimplemented = sum(
        1 for result in traceability_results
        if result["status"] == "No Evidence Found"
    )

    high_risks = sum(
        1 for risk in risk_results
        if risk["risk_level"] == "High"
    )

    medium_risks = sum(
        1 for risk in risk_results
        if risk["risk_level"] == "Medium"
    )

    low_risks = sum(
        1 for risk in risk_results
        if risk["risk_level"] == "Low"
    )

    total_actions = sum(
        len(item["recommended_actions"])
        for item in recovery_plan
    )

    coverage_analysis = (
        generate_requirement_coverage(combined_assessment)
        if combined_assessment is not None
        else None
    )

    return {
        "total_requirements": total_requirements,
        "requirements_with_evidence": implemented,
        "requirements_without_evidence": unimplemented,
        "risk_summary": {
            "high": high_risks,
            "medium": medium_risks,
            "low": low_risks
        },
        "total_untracked_files": len(scope_issues),
        "total_recovery_actions": total_actions,
        "project_summary": {
            "total_requirements": total_requirements,
            "total_source_files": total_source_files
        },
        "rule_based_summary": {
            "requirements_with_keyword_evidence": implemented,
            "requirements_without_keyword_evidence": unimplemented
        },
        "coverage_analysis": coverage_analysis,
        "scope_summary": {
            "total_untracked_files": len(scope_issues)
        },
        "recovery_summary": {
            "total_recovery_actions": total_actions
        }
    }


@app.post("/project-analytics")
async def project_analytics_api(
    file: UploadFile = File(...),
    project_path: str = Form(...),
    changed_files: str = Form("")
):

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a .txt requirements file"
        )

    try:
        content = await file.read()
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Requirements file must be UTF-8 encoded"
        )

    requirements = extract_requirements(text)

    try:
        source_files = scan_project_files(project_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    normalized_path = str(Path(project_path).resolve()).lower()

    project_id = hashlib.sha256(
        normalized_path.encode("utf-8")
    ).hexdigest()[:16]

    ingestion_result = ingest_project_files(
        source_files,
        project_id=project_id
    )

    rag_results = retrieve_for_requirements(
        requirements,
        top_k=3,
        project_id=project_id
    )

    combined_assessment = build_combined_assessment(
        requirements,
        traceability_results,
        rag_results
    )

    changed_file_list = [
        path.strip()
        for path in changed_files.split(",")
        if path.strip()
    ]

    impact_results = analyze_change_impact(
        changed_file_list,
        traceability_results
    )

    scope_issues = detect_scope_creep(
        traceability_results,
        source_files
    )

    risk_results = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    recovery_plan = generate_recovery_plan(risk_results)

    analytics = generate_project_analytics(
        requirements,
        traceability_results,
        risk_results,
        scope_issues,
        recovery_plan,
        total_source_files=len(source_files),
        combined_assessment=combined_assessment
    )

    return {
        "project_id": project_id,
        "ingestion_summary": ingestion_result,
        "analytics": analytics,
        "combined_assessment": combined_assessment
    }
