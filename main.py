from pathlib import Path
import re
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
import hashlib

from rag_engine import (
    ingest_project_files,
    retrieve_for_requirements
)

app = FastAPI(title="Drift Sentinel")


def extract_requirements(text: str):
    requirements = []

    for line in text.splitlines():
        match = re.match(r"^(REQ-\d+)\s*:\s*(.+)$", line.strip())

        if match:
            requirement = {
                "id": match.group(1),
                "description": match.group(2)
            }

            requirements.append(requirement)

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

        # Check duplicate IDs
        if req_id in seen_ids:
            issues.append({
                "requirement_id": req_id,
                "issue": "Duplicate requirement ID"
            })
        else:
            seen_ids.add(req_id)

        # Check duplicate descriptions
        if normalized_description in seen_descriptions:
            issues.append({
                "requirement_id": req_id,
                "issue": "Duplicate requirement description"
            })
        else:
            seen_descriptions.add(normalized_description)

        # Check vague wording
        for word in vague_words:
            if re.search(r"\b" + re.escape(word) + r"\b", normalized_description):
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

    measurable_patterns = [
        r"\d+",
        r"within",
        r"at least",
        r"at most",
        r"maximum",
        r"minimum"
    ]

    for req in requirements:

        description = req["description"].lower()

        # Identify functional behaviour
        is_functional = any(
            re.search(r"\b" + re.escape(word) + r"\b", description)
            for word in functional_keywords
        )

        # Identify quality attributes
        quality_attributes = []

        for attribute, keywords in quality_keywords.items():

            if any(
                re.search(r"\b" + re.escape(word) + r"\b", description)
                for word in keywords
            ):
                quality_attributes.append(attribute)

        # Identify requirement type
        if is_functional:
            req_type = "Functional"

        elif quality_attributes:
            req_type = "Non-Functional"

        else:
            req_type = "Needs Review"

        # Identify vague terms
        vague_found = [
            word for word in vague_words
            if re.search(r"\b" + re.escape(word) + r"\b", description)
        ]

        if vague_found:
            clarity = "Needs Improvement"
        else:
            clarity = "Clear"

        # Check testability
        has_numeric_value = bool(
            re.search(r"\b\d+(?:\.\d+)?\b", description)
        )

        has_verifiable_condition = any(
            phrase in description
            for phrase in [
                "at least",
                "at most",
                "maximum",
                "minimum",
                "within",
                "must be",
                "must allow",
                "must send",
                "must display"
            ]
        )

        if has_numeric_value and has_verifiable_condition:
            testability = "Measurable"

        elif is_functional:
            testability = "Potentially Testable"

        else:
            testability = "Needs Review"

        # Generate explanation and suggestion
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

        # Add every requirement to the analysis list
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


def scan_project_files(project_path):

    project_folder = Path(project_path)

    if not project_folder.exists() or not project_folder.is_dir():
        raise ValueError("Invalid project folder")

    source_files = []

    ignored_folders = {
        "venv",
        ".venv",
        "__pycache__",
        "node_modules",
        ".git",
        "dist",
        "build",
        ".idea",
        ".vscode"
    }

    supported_extensions = {
        ".py", ".java", ".js", ".jsx",
        ".ts", ".tsx", ".cpp", ".c",
        ".h", ".hpp", ".cs", ".go",
        ".php", ".rb", ".swift", ".kt"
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

        if file_path.suffix.lower() not in supported_extensions:
            continue

        if any(
            folder.lower() in ignored_folders
            for folder in file_path.parts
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




def trace_requirements(requirements, source_files):

    trace_results = []

    stop_words = {
        "the", "must", "should", "be", "able", "to",
        "a", "an", "for", "of", "in", "on", "and",
        "system", "users", "user", "admin"
    }

    synonym_map = {
        "registered": "register",
        "registration": "register",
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
        "showing": "show"
    }

    def normalize_words(text):

        text = text.lower()

        text = re.sub(r"\blog\s+in\b", "login", text)
        text = re.sub(r"\blog\s+out\b", "logout", text)

        words = re.findall(r"[a-zA-Z]+", text)

        normalized = []

        for word in words:
            word = synonym_map.get(word, word)
            normalized.append(word)

        return normalized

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

            if matched_keywords:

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

        if matched_files:
            status = "Potential Evidence Found"
        else:
            status = "No Evidence Found"

        trace_results.append({
            "requirement_id": req["id"],
            "description": description,
            "status": status,
            "matched_files": matched_files
        })

    return trace_results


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


@app.post("/trace-project")
async def trace_project_api(
    file: UploadFile = File(...),
    project_path: str = Form(...)
):

    # 1. Validate requirements file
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

    # 2. Extract requirements
    requirements = extract_requirements(text)

    # 3. Scan source project
    try:
        source_files = scan_project_files(project_path)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # 4. Existing rule-based traceability
    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    # 5. Generate stable project ID
    normalized_path = str(
        Path(project_path).resolve()
    ).lower()

    project_id = hashlib.sha256(
        normalized_path.encode("utf-8")
    ).hexdigest()[:16]

    # 6. RAG source code ingestion
    ingestion_result = ingest_project_files(
        source_files,
        project_id=project_id
    )

    # 7. RAG semantic retrieval and verification
    rag_results = retrieve_for_requirements(
        requirements,
        top_k=3,
        project_id=project_id
    )

    # 8. Create lookup dictionaries
    rule_results_map = {
        result["requirement_id"]: result
        for result in traceability_results
    }

    rag_results_map = {
        result["requirement_id"]: result
        for result in rag_results
    }

    # 9. Combined requirement assessment
    combined_assessment = []

    for requirement in requirements:

        requirement_id = requirement["id"]

        rule_result = rule_results_map.get(
            requirement_id, {}
        )

        rag_result = rag_results_map.get(
            requirement_id, {}
        )

        matched_files = rule_result.get(
            "matched_files", []
        )

        retrieved_evidence = rag_result.get(
            "retrieved_evidence", []
        )

        has_potential_evidence = any(
            evidence.get("verification", {}).get(
                "classification"
            ) == "Potential Evidence"
            for evidence in retrieved_evidence
        )

        if has_potential_evidence:

            assessment = (
                "Potential Implementation Evidence Found"
            )

        elif retrieved_evidence:

            assessment = (
                "Relevant Code Found - Insufficient Evidence"
            )

        elif matched_files:

            assessment = (
                "Keyword Match Only - Requires Validation"
            )

        else:

            assessment = "No Relevant Evidence Found"

        combined_assessment.append({
            "requirement_id": requirement_id,
            "description": requirement["description"],
            "assessment": assessment,
            "rule_based_matches": matched_files,
            "rag_evidence": retrieved_evidence
        })

    # 10. Return all analysis results
    
    # 10. Generate requirement coverage
    coverage_analysis = generate_requirement_coverage(
        combined_assessment
    )

    # 11. Return all analysis results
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
                "reason": "No requirement is currently linked to this source file."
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
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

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
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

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
def generate_recovery_plan(risk_results):

    recovery_plan = []

    for risk in risk_results:

        actions = []

        if risk["requirement_id"] is None:

            actions.append(
                "Review untracked source files and verify whether they belong to the approved project scope."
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
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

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

def generate_requirement_coverage(combined_assessment):

    total = len(combined_assessment)

    potential_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] ==
        "Potential Implementation Evidence Found"
    )

    insufficient_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] ==
        "Relevant Code Found - Insufficient Evidence"
    )

    keyword_only_matches = sum(
        1 for item in combined_assessment
        if item["assessment"] ==
        "Keyword Match Only - Requires Validation"
    )

    no_evidence = sum(
        1 for item in combined_assessment
        if item["assessment"] ==
        "No Relevant Evidence Found"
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
        "potential_coverage_percentage": round(
            potential_coverage, 2
        )
    }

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

    # Existing rule-based metrics
    implemented = sum(
        1 for result in traceability_results
        if result["status"] == "Potential Evidence Found"
    )

    unimplemented = sum(
        1 for result in traceability_results
        if result["status"] == "No Evidence Found"
    )

    # Risk distribution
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

    # Recovery actions
    total_actions = sum(
        len(item["recommended_actions"])
        for item in recovery_plan
    )

    # RAG-based coverage metrics
    coverage_analysis = (
        generate_requirement_coverage(combined_assessment)
        if combined_assessment is not None
        else None
    )

   
    return {
        # Backward compatibility with existing tests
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

        # New structured analytics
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
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    traceability_results = trace_requirements(
        requirements,
        source_files
    )

    # Generate the same stable project ID used by /trace-project
    normalized_path = str(
        Path(project_path).resolve()
    ).lower()

    project_id = hashlib.sha256(
        normalized_path.encode("utf-8")
    ).hexdigest()[:16]

    # Ingest source files into the RAG database
    ingestion_result = ingest_project_files(
        source_files,
        project_id=project_id
    )

    # Retrieve semantic evidence for each requirement
    rag_results = retrieve_for_requirements(
        requirements,
        top_k=3,
        project_id=project_id
    )

    # Create lookup dictionaries
    rule_results_map = {
        result["requirement_id"]: result
        for result in traceability_results
    }

    rag_results_map = {
        result["requirement_id"]: result
        for result in rag_results
    }

    # Combine rule-based and RAG assessments
    combined_assessment = []

    for requirement in requirements:

        requirement_id = requirement["id"]

        rule_result = rule_results_map.get(
            requirement_id, {}
        )

        rag_result = rag_results_map.get(
            requirement_id, {}
        )

        matched_files = rule_result.get(
            "matched_files", []
        )

        retrieved_evidence = rag_result.get(
            "retrieved_evidence", []
        )

        has_potential_evidence = any(
            evidence.get("verification", {}).get(
                "classification"
            ) == "Potential Evidence"
            for evidence in retrieved_evidence
        )

        if has_potential_evidence:
            assessment = (
                "Potential Implementation Evidence Found"
            )

        elif retrieved_evidence:
            assessment = (
                "Relevant Code Found - Insufficient Evidence"
            )

        elif matched_files:
            assessment = (
                "Keyword Match Only - Requires Validation"
            )

        else:
            assessment = "No Relevant Evidence Found"

        combined_assessment.append({
            "requirement_id": requirement_id,
            "description": requirement["description"],
            "assessment": assessment,
            "rule_based_matches": matched_files,
            "rag_evidence": retrieved_evidence
        })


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