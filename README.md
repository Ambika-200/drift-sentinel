# Drift Sentinel
### AI-Powered Software Requirement and Project Risk Analysis Platform

Drift Sentinel is an AI-powered project analysis platform designed to analyze software requirements and source code to identify potential implementation gaps, requirement quality issues, and project risks.

It combines rule-based analysis with Retrieval-Augmented Generation (RAG) techniques to retrieve semantically relevant code evidence for software requirements.

## Problem Statement

During software development, requirements may be ambiguous, incomplete, or disconnected from actual implementation.

Drift Sentinel aims to help identify:
- Poor-quality or unclear requirements.
- Potential gaps between requirements and source code.
- Missing implementation evidence.
- Potential untracked implementation.
- Project risks and possible recovery actions.

## Key Features

1. **Requirement Extraction** – Extracts structured requirements from uploaded text files.
2. **Requirement Quality Analysis** – Identifies duplicate requirements and vague descriptions.
3. **Requirement Format Validation** – Checks requirement formatting.
4. **Requirement Analysis** – Examines functional and non-functional requirements.
5. **Requirement Traceability** – Finds potential links between requirements and source files.
6. **RAG-Based Code Retrieval** – Retrieves semantically relevant code chunks using embeddings.
7. **Evidence Verification** – Applies heuristic checks to assess whether retrieved code contains meaningful implementation evidence.
8. **Change Impact Analysis** – Identifies potentially affected requirements.
9. **Scope Creep Detection** – Flags source files without linked requirements.
10. **Risk Prediction** – Estimates project risks using rule-based criteria.
11. **Recovery Planning** – Suggests actions to address identified risks.
12. **Project Analytics** – Summarizes requirement coverage, evidence, risks, and project findings.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| API Testing | Swagger UI |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Semantic Similarity | Sentence Transformers |
| Testing | Pytest |
| Version Control | Git and GitHub |

## How RAG Works in Drift Sentinel

The RAG pipeline follows these steps:

1. Source code files are collected and processed.
2. Source code is divided into smaller chunks.
3. Each chunk is converted into a numerical vector using the embedding model.
4. Embeddings and metadata are stored in ChromaDB.
5. A software requirement is converted into an embedding.
6. ChromaDB retrieves semantically similar code chunks.
7. A heuristic verification stage evaluates the retrieved evidence.
8. Results are combined with rule-based traceability analysis.

**Important:** Semantic similarity does not prove that a feature is correctly implemented. Retrieved evidence is treated as potential evidence and requires further validation.

## Project Architecture

```text
             Software Requirements
                       |
                       v
              Requirement Extraction
                       |
                       v
             Requirement Analysis
                       |
                       v
              Source Code Scanning
                       |
              +--------+--------+
              |                 |
              v                 v
       Rule-Based Analysis   RAG Pipeline
                                  |
                                  v
                           Code Chunking
                                  |
                                  v
                            Embeddings
                                  |
                                  v
                             ChromaDB
                                  |
                                  v
                         Evidence Retrieval
                                  |
                                  v
                         Evidence Verification
              |                 |
              +--------+--------+
                       |
                       v
                Combined Analysis
                       |
                       v
              Risk and Project Analytics
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Ambika-200/drift-sentinel.git
cd drift-sentinel
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install fastapi uvicorn python-multipart chromadb sentence-transformers pytest
```

### 5. Start the Application

```bash
python -m uvicorn main:app --reload
```

### 6. Open Swagger UI

Visit:

http://127.0.0.1:8000/docs

Use Swagger UI to explore and test the available API endpoints.

## Running Tests

Run the complete test suite:

```bash
pytest -q
```

The project has successfully passed **84 tests** in the current development test run.

## Project Status

**Backend and RAG development:** Implemented  
**Automated testing:** 84 tests passed in the latest confirmed run  
**GitHub repository:** Published  
**Frontend and deployment:** Planned

## Future Enhancements

- Interactive React dashboard.
- Visual requirement coverage and risk analytics.
- Secure project archive uploads.
- Improved code-level verification.
- Cloud deployment.
- More advanced change-impact analysis.

## Repository

GitHub: https://github.com/Ambika-200/drift-sentinel

---

*Drift Sentinel is an academic and portfolio project exploring the application of RAG, semantic search, and software project analysis.*