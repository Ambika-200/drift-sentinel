import io
import zipfile
import pytest

from main import scan_uploaded_zip
from main import extract_requirements
from main import validate_requirement_format
from main import check_requirement_quality
from main import trace_requirements
from main import scan_project_files
import tempfile
from pathlib import Path
from main import analyze_change_impact
from main import detect_scope_creep
from main import predict_project_risks
from main import generate_recovery_plan
from main import generate_project_analytics
from fastapi.testclient import TestClient
from main import app
from main import analyze_requirements


def test_extract_requirements():

    text = """
    REQ-01: Users must register an account.
    REQ-02: Users must log in securely.
    """

    result = extract_requirements(text)

    assert len(result) == 2
    assert result[0]["id"] == "REQ-01"
    assert result[1]["id"] == "REQ-02"


def test_invalid_requirement_format():

    text = """
    REQ-01: Users must register.
    REQ-02 Users must login.
    REQ-03:
    """

    result = validate_requirement_format(text)

    assert len(result) == 2
    assert result[0]["line"] == 3
    assert result[1]["line"] == 4


def test_duplicate_requirement_ids():

    requirements = [
        {"id": "REQ-01", "description": "Users can register."},
        {"id": "REQ-01", "description": "Users can log in."}
    ]

    result = check_requirement_quality(requirements)

    assert len(result) > 0


def test_requirement_traceability():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must be able to log in securely."
        }
    ]

    source_files = [
        {
            "file": "auth/login.py",
            "code": "def login_user(username, password): pass"
        }
    ]

    result = trace_requirements(requirements, source_files)

    assert result[0]["status"] == "Potential Evidence Found"
    assert result[0]["matched_files"][0]["file"] == "auth/login.py"
def test_invalid_project_folder():

    invalid_path = "C:/this_folder_does_not_exist"

    try:
        scan_project_files(invalid_path)
        assert False, "Expected ValueError"
    except ValueError:
        assert True
def test_empty_project_folder():

    with tempfile.TemporaryDirectory() as temp_folder:

        result = scan_project_files(temp_folder)

        assert result == []
def test_scanner_ignores_non_python_files():

    with tempfile.TemporaryDirectory() as temp_folder:

        project = Path(temp_folder)

        (project / "main.py").write_text(
            "print('Hello')",
            encoding="utf-8"
        )

        (project / "notes.txt").write_text(
            "This is a text file",
            encoding="utf-8"
        )

        result = scan_project_files(temp_folder)

        assert len(result) == 1
        assert result[0]["file"] == "main.py"
def test_scanner_ignores_venv():

    with tempfile.TemporaryDirectory() as temp_folder:

        project = Path(temp_folder)

        (project / "main.py").write_text(
            "print('Hello')",
            encoding="utf-8"
        )

        venv_folder = project / "venv"
        venv_folder.mkdir()

        (venv_folder / "unwanted.py").write_text(
            "print('Ignore me')",
            encoding="utf-8"
        )

        result = scan_project_files(temp_folder)

        assert len(result) == 1
        assert result[0]["file"] == "main.py"
def test_scanner_reads_nested_python_files():

    with tempfile.TemporaryDirectory() as temp_folder:

        project = Path(temp_folder)

        (project / "main.py").write_text(
            "print('Main')",
            encoding="utf-8"
        )

        auth_folder = project / "auth"
        auth_folder.mkdir()

        (auth_folder / "login.py").write_text(
            "def login(): pass",
            encoding="utf-8"
        )

        result = scan_project_files(temp_folder)

        scanned_files = {
            item["file"].replace("\\", "/")
            for item in result
        }

        assert len(result) == 2
        assert "main.py" in scanned_files
        assert "auth/login.py" in scanned_files
def test_duplicate_requirement_descriptions():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users can register an account."
        },
        {
            "id": "REQ-02",
            "description": "Users can register an account."
        }
    ]

    result = check_requirement_quality(requirements)

    assert len(result) > 0
def test_vague_requirement_detection():

    requirements = [
        {
            "id": "REQ-01",
            "description": "The system must be user-friendly."
        }
    ]

    result = check_requirement_quality(requirements)

    assert len(result) > 0
def test_extract_requirements_empty_input():

    text = ""

    result = extract_requirements(text)

    assert result == []
def test_requirement_with_missing_description():

    text = "REQ-01:"

    result = validate_requirement_format(text)

    assert len(result) == 1
    assert result[0]["line"] == 1
def test_traceability_with_no_source_files():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must register an account."
        }
    ]

    source_files = []

    result = trace_requirements(requirements, source_files)

    assert len(result) == 1
    assert result[0]["status"] == "No Evidence Found"
    assert result[0]["matched_files"] == []
def test_traceability_multiple_requirements():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must log in securely."
        },
        {
            "id": "REQ-02",
            "description": "Users must register an account."
        }
    ]

    source_files = [
        {
            "file": "auth/login.py",
            "code": "def login_user(username, password): pass"
        }
    ]

    result = trace_requirements(requirements, source_files)

    assert len(result) == 2

    assert result[0]["status"] == "Potential Evidence Found"
    assert result[1]["status"] == "No Evidence Found"
def test_change_impact_detection():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "description": "Users must log in securely.",
            "status": "Potential Evidence Found",
            "matched_files": [
                {
                    "file": "auth/login.py",
                    "matched_keywords": ["login"]
                }
            ]
        }
    ]

    changed_files = ["auth/login.py"]

    result = analyze_change_impact(
        changed_files,
        traceability_results
    )

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-01"
    assert result[0]["impact"] == "Direct Impact"
def test_no_impact_for_unrelated_file():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "description": "Users must log in securely.",
            "status": "Potential Evidence Found",
            "matched_files": [
                {
                    "file": "auth/login.py",
                    "matched_keywords": ["login"]
                }
            ]
        }
    ]

    changed_files = ["events/event_manager.py"]

    result = analyze_change_impact(
        changed_files,
        traceability_results
    )

    assert result == []
def test_multiple_requirements_affected_by_same_file():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "description": "Users must log in.",
            "matched_files": [
                {"file": "auth/login.py", "matched_keywords": ["login"]}
            ]
        },
        {
            "requirement_id": "REQ-02",
            "description": "Users must log out.",
            "matched_files": [
                {"file": "auth/login.py", "matched_keywords": ["logout"]}
            ]
        }
    ]

    changed_files = ["auth/login.py"]

    result = analyze_change_impact(
        changed_files,
        traceability_results
    )

    assert len(result) == 2
    assert result[0]["requirement_id"] == "REQ-01"
    assert result[1]["requirement_id"] == "REQ-02"
def test_multiple_changed_files():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "description": "Users must log in.",
            "matched_files": [
                {"file": "auth/login.py", "matched_keywords": ["login"]}
            ]
        },
        {
            "requirement_id": "REQ-02",
            "description": "Users must register.",
            "matched_files": [
                {"file": "auth/register.py", "matched_keywords": ["register"]}
            ]
        }
    ]

    changed_files = [
        "auth/login.py",
        "auth/register.py"
    ]

    result = analyze_change_impact(
        changed_files,
        traceability_results
    )

    assert len(result) == 2
    assert result[0]["requirement_id"] == "REQ-01"
    assert result[1]["requirement_id"] == "REQ-02"
def test_scope_creep_detection():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "matched_files": [
                {"file": "auth/login.py"}
            ]
        }
    ]

    source_files = [
        {"file": "auth/login.py", "code": "login code"},
        {"file": "events/event_manager.py", "code": "event code"}
    ]

    result = detect_scope_creep(
        traceability_results,
        source_files
    )

    assert len(result) == 1
    assert result[0]["file"] == "events/event_manager.py"
    assert result[0]["status"] == "Potential Untracked Implementation"
def test_no_scope_creep_when_all_files_are_tracked():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "matched_files": [
                {"file": "auth/login.py"}
            ]
        }
    ]

    source_files = [
        {"file": "auth/login.py", "code": "login code"}
    ]

    result = detect_scope_creep(
        traceability_results,
        source_files
    )

    assert result == []
def test_scope_creep_with_empty_source_files():

    traceability_results = []

    source_files = []

    result = detect_scope_creep(
        traceability_results,
        source_files
    )

    assert result == []
def test_high_risk_prediction():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "status": "No Evidence Found"
        }
    ]

    impact_results = []
    scope_issues = []

    result = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-01"
    assert result[0]["risk_score"] == 3
    assert result[0]["risk_level"] == "High"
def test_medium_risk_prediction():

    traceability_results = [
        {
            "requirement_id": "REQ-01",
            "status": "Potential Evidence Found"
        }
    ]

    impact_results = [
        {
            "requirement_id": "REQ-01",
            "impact": "Direct Impact"
        }
    ]

    scope_issues = []

    result = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    assert len(result) == 1
    assert result[0]["risk_score"] == 2
    assert result[0]["risk_level"] == "Medium"
def test_project_risk_from_untracked_files():

    traceability_results = []
    impact_results = []

    scope_issues = [
        {"file": "events/event_manager.py"},
        {"file": "reports/report.py"}
    ]

    result = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    assert len(result) == 1
    assert result[0]["requirement_id"] is None
    assert result[0]["risk_score"] == 4
    assert result[0]["risk_level"] == "High"
def test_project_risk_from_untracked_files():

    traceability_results = []
    impact_results = []

    scope_issues = [
        {"file": "events/event_manager.py"},
        {"file": "reports/report.py"}
    ]

    result = predict_project_risks(
        traceability_results,
        impact_results,
        scope_issues
    )

    assert len(result) == 1
    assert result[0]["requirement_id"] is None
    assert result[0]["risk_score"] == 4
    assert result[0]["risk_level"] == "High"
def test_recovery_plan_for_missing_implementation():

    risk_results = [
        {
            "requirement_id": "REQ-01",
            "risk_level": "High",
            "reasons": [
                "No implementation evidence found"
            ]
        }
    ]

    result = generate_recovery_plan(risk_results)

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-01"
    assert len(result[0]["recommended_actions"]) == 1
    assert "implement the missing functionality" in (
        result[0]["recommended_actions"][0]
    )
def test_recovery_plan_for_changed_code():

    risk_results = [
        {
            "requirement_id": "REQ-02",
            "risk_level": "Medium",
            "reasons": [
                "Requirement affected by a code change"
            ]
        }
    ]

    result = generate_recovery_plan(risk_results)

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-02"

    assert any(
        "run relevant tests" in action
        for action in result[0]["recommended_actions"]
    )
def test_recovery_plan_for_untracked_files():

    risk_results = [
        {
            "requirement_id": None,
            "risk_level": "Medium",
            "reasons": [
                "2 untracked source file(s) found"
            ]
        }
    ]

    result = generate_recovery_plan(risk_results)

    assert len(result) == 1
    assert result[0]["requirement_id"] is None

    assert any(
        "untracked source files" in action
        for action in result[0]["recommended_actions"]
    )
def test_project_analytics():

    requirements = [
        {"id": "REQ-01"},
        {"id": "REQ-02"}
    ]

    traceability_results = [
        {"status": "Potential Evidence Found"},
        {"status": "No Evidence Found"}
    ]

    risk_results = [
        {"risk_level": "High"},
        {"risk_level": "Medium"}
    ]

    scope_issues = [
        {"file": "events/event_manager.py"}
    ]

    recovery_plan = [
        {"recommended_actions": ["Implement missing functionality"]},
        {"recommended_actions": ["Run relevant tests"]}
    ]

    result = generate_project_analytics(
        requirements,
        traceability_results,
        risk_results,
        scope_issues,
        recovery_plan
    )

    assert result["total_requirements"] == 2
    assert result["requirements_with_evidence"] == 1
    assert result["requirements_without_evidence"] == 1
    assert result["risk_summary"]["high"] == 1
    assert result["risk_summary"]["medium"] == 1
    assert result["total_untracked_files"] == 1
    assert result["total_recovery_actions"] == 2
def test_empty_project_analytics():

    result = generate_project_analytics(
        requirements=[],
        traceability_results=[],
        risk_results=[],
        scope_issues=[],
        recovery_plan=[]
    )

    assert result["total_requirements"] == 0
    assert result["requirements_with_evidence"] == 0
    assert result["requirements_without_evidence"] == 0
    assert result["risk_summary"]["high"] == 0
    assert result["risk_summary"]["medium"] == 0
    assert result["risk_summary"]["low"] == 0
    assert result["total_untracked_files"] == 0
    assert result["total_recovery_actions"] == 0
def test_upload_invalid_utf8_file():

    client = TestClient(app)

    response = client.post(
        "/upload-requirements",
        files={
            "file": (
                "invalid.txt",
                b"\xff\xfe\xfa",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Uploaded file must be a valid UTF-8 text file."
    )
def test_upload_empty_file():

    client = TestClient(app)

    response = client.post(
        "/upload-requirements",
        files={
            "file": (
                "empty.txt",
                b"",
                "text/plain"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["total_requirements"] == 0
def test_upload_valid_requirements_file():

    client = TestClient(app)

    response = client.post(
        "/upload-requirements",
        files={
            "file": (
                "requirements.txt",
                b"REQ-01: Users must register an account.\nREQ-02: Users must log in securely.",
                "text/plain"
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_requirements"] == 2
    assert len(data["requirements"]) == 2
    assert data["requirements"][0]["id"] == "REQ-01"
def test_vague_word_does_not_match_inside_another_word():

    requirements = [
        {
            "id": "REQ-01",
            "description": "The system should display breakfast options."
        }
    ]

    result = check_requirement_quality(requirements)

    assert result == []
def test_vague_word_is_detected_as_complete_word():

    requirements = [
        {
            "id": "REQ-01",
            "description": "The system should respond fast."
        }
    ]

    result = check_requirement_quality(requirements)

    assert len(result) == 1
    assert result[0]["issue"] == "Potentially vague wording: 'fast'"
def test_analyze_functional_requirement():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must be able to register an account."
        }
    ]

    result = analyze_requirements(requirements)

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-01"
    assert result[0]["type"] == "Functional"
def test_analyze_non_functional_requirement():

    requirements = [
        {
            "id": "REQ-02",
            "description": "The system must respond within 2 seconds."
        }
    ]

    result = analyze_requirements(requirements)

    assert len(result) == 1
    assert result[0]["requirement_id"] == "REQ-02"
    assert result[0]["type"] == "Non-Functional"
def test_analyze_vague_requirement():

    requirements = [
        {
            "id": "REQ-03",
            "description": "The system must be user-friendly."
        }
    ]

    result = analyze_requirements(requirements)

    assert len(result) == 1
    assert result[0]["clarity"] == "Needs Improvement"
    assert "user-friendly" in result[0]["vague_terms_found"]
def test_analyze_multiple_requirements():

    requirements = [
        {
            "id": "REQ-10",
            "description": "Users must register an account."
        },
        {
            "id": "REQ-20",
            "description": "The system must respond within 2 seconds."
        }
    ]

    result = analyze_requirements(requirements)

    assert len(result) == 2
    assert result[0]["requirement_id"] == "REQ-10"
    assert result[1]["requirement_id"] == "REQ-20"
def test_analyze_empty_requirements():

    result = analyze_requirements([])

    assert result == []
def test_analyzer_does_not_detect_vague_word_inside_another_word():

    requirements = [
        {
            "id": "REQ-01",
            "description": "The system must display breakfast options."
        }
    ]

    result = analyze_requirements(requirements)

    assert result[0]["vague_terms_found"] == []
    assert result[0]["clarity"] == "Clear"

def test_scan_project_files_supports_multiple_languages(tmp_path):

    (tmp_path / "app.java").write_text(
        "class App {}",
        encoding="utf-8"
    )

    (tmp_path / "script.js").write_text(
        "function registerUser() {}",
        encoding="utf-8"
    )

    (tmp_path / "service.py").write_text(
        "def delete_user(): pass",
        encoding="utf-8"
    )

    (tmp_path / "notes.txt").write_text(
        "Project notes",
        encoding="utf-8"
    )

    result = scan_project_files(str(tmp_path))

    found_files = {item["file"] for item in result}

    assert found_files == {
        "app.java",
        "script.js",
        "service.py"
    }

def test_scan_project_files_ignores_dependency_folders(tmp_path):

    (tmp_path / "main.py").write_text(
        "print('main')",
        encoding="utf-8"
    )

    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()

    (node_modules / "library.js").write_text(
        "console.log('library')",
        encoding="utf-8"
    )

    build_folder = tmp_path / "build"
    build_folder.mkdir()

    (build_folder / "generated.py").write_text(
        "print('generated')",
        encoding="utf-8"
    )

    result = scan_project_files(str(tmp_path))

    found_files = {item["file"] for item in result}

    assert found_files == {"main.py"}
def test_scan_project_files_returns_language_metadata(tmp_path):

    (tmp_path / "app.java").write_text(
        "class App {}",
        encoding="utf-8"
    )

    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8"
    )

    result = scan_project_files(str(tmp_path))

    languages = {
        item["file"]: item["language"]
        for item in result
    }

    assert languages["app.java"] == "Java"
    assert languages["main.py"] == "Python"
def test_trace_requirements_includes_source_language():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must login"
        }
    ]

    source_files = [
        {
            "file": "auth/login.java",
            "language": "Java",
            "code": "def login_user(): pass"
        }
    ]

    result = trace_requirements(requirements, source_files)

    assert result[0]["matched_files"][0]["language"] == "Java"
def test_trace_requirements_returns_evidence_snippets():

    requirements = [
        {
            "id": "REQ-01",
            "description": "Users must login"
        }
    ]

    source_files = [
        {
            "file": "auth/login.py",
            "language": "Python",
            "code": "def login_user(username, password):\n    return True"
        }
    ]

    result = trace_requirements(requirements, source_files)

    snippets = result[0]["matched_files"][0]["evidence_snippets"]

    assert len(snippets) == 1
    assert snippets[0]["line_number"] == 1
    assert "login_user" in snippets[0]["content"]
    assert "login" in snippets[0]["matched_keywords"]

def create_test_zip(files):
    """Create an in-memory ZIP archive for testing."""
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        for filename, content in files.items():
            archive.writestr(filename, content)

    return buffer.getvalue()


def test_scan_uploaded_zip_reads_supported_files():

    zip_content = create_test_zip({
        "main.py": "print('hello')",
        "app.java": "class App {}",
        "script.js": "console.log('hello')"
    })

    result = scan_uploaded_zip(zip_content)

    assert len(result) == 3

    found_files = {item["file"] for item in result}

    assert found_files == {
        "main.py",
        "app.java",
        "script.js"
    }


def test_scan_uploaded_zip_ignores_dependency_folders():

    zip_content = create_test_zip({
        "main.py": "print('main')",
        "venv/unwanted.py": "print('ignored')",
        "node_modules/library.js": "console.log('ignored')"
    })

    result = scan_uploaded_zip(zip_content)

    assert len(result) == 1
    assert result[0]["file"] == "main.py"


def test_scan_uploaded_zip_rejects_empty_archive_content():

    with pytest.raises(ValueError, match="empty"):
        scan_uploaded_zip(b"")


def test_scan_uploaded_zip_rejects_invalid_zip():

    with pytest.raises(ValueError, match="valid ZIP"):
        scan_uploaded_zip(b"this is not a zip file")


def test_scan_uploaded_zip_rejects_path_traversal():

    zip_content = create_test_zip({
        "../outside.py": "print('unsafe')"
    })

    with pytest.raises(ValueError, match="unsafe file path"):
        scan_uploaded_zip(zip_content)


def test_scan_uploaded_zip_rejects_unsupported_files_only():

    zip_content = create_test_zip({
        "notes.txt": "Some notes",
        "image.png": "fake image content"
    })

    with pytest.raises(ValueError, match="supported source code"):
        scan_uploaded_zip(zip_content)


def test_scan_uploaded_zip_rejects_oversized_archive():

    oversized_content = b"A" * (20 * 1024 * 1024 + 1)

    with pytest.raises(ValueError, match="20 MB limit"):
        scan_uploaded_zip(oversized_content)
