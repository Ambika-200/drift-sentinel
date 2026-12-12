# Drift Sentinel
### AI-Powered Software Requirement and Project Risk Analysis Platform

Drift Sentinel is an AI-powered software project analysis platform designed to analyze software requirements and source code to identify potential implementation gaps, requirement quality issues, and project risks.

It combines rule-based analysis with Retrieval-Augmented Generation (RAG) techniques to retrieve semantically relevant code evidence for software requirements.

The platform helps developers understand how software requirements relate to the actual source code and identify areas that may require further validation.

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
3. **Requirement Format Validation** – Checks requirement formatting and consistency.
4. **Requirement Classification** – Analyzes functional and non-functional requirements.
5. **Requirement Traceability** – Identifies potential links between requirements and source files.
6. **RAG-Based Code Retrieval** – Retrieves semantically relevant source-code chunks using embeddings.
7. **Evidence Verification** – Applies heuristic checks to assess whether retrieved code contains meaningful implementation evidence.
8. **ZIP Project Upload** – Accepts compressed source-code projects for analysis, with archive validation and extraction safeguards.
9. **Change Impact Analysis** – Identifies potentially affected requirements when project files change.
10. **Scope Creep Detection** – Flags source files that may not be linked to existing requirements.
11. **Risk Prediction** – Estimates project risks using rule-based criteria.
12. **Recovery Planning** – Suggests actions to address identified risks.
13. **Project Analytics** – Summarizes requirement coverage, evidence, risks, and project findings.
14. **Interactive Dashboard** – Provides a React-based interface for uploading projects and viewing analysis results.
15. **Retrieval Evaluation** – Evaluates semantic retrieval performance using Precision, Recall, F1-score, MRR, and negative-query rejection.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, Vite |
| API Testing | Swagger UI |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Semantic Similarity | Sentence Transformers |
| Data Processing | Python |
| Automated Testing | Pytest |
| Version Control | Git and GitHub |

## How RAG Works in Drift Sentinel

The RAG pipeline follows these steps:

1. Source-code files are collected and processed.
2. Source code is divided into smaller chunks.
3. Each chunk is converted into a numerical vector using the embedding model.
4. Embeddings and metadata are stored in ChromaDB.
5. A software requirement is converted into an embedding.
6. ChromaDB retrieves semantically similar code chunks.
7. A heuristic verification stage evaluates the retrieved evidence.
8. Retrieved evidence is combined with rule-based traceability analysis.
9. The platform presents potential implementation evidence and analysis results.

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
                           |
                           v
                    React Dashboard
```

## RAG Retrieval Evaluation

Drift Sentinel includes a semantic retrieval evaluation pipeline to measure how effectively the RAG system retrieves relevant source-code evidence for software requirements.

### Evaluation Setup

- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Vector database: ChromaDB
- Evaluation queries: 17
- Positive queries: 10
- Negative queries: 7
- Retrieval configuration: Top-K = 3
- Similarity thresholds tested: 0.25, 0.30, 0.38, 0.45, 0.50

### Evaluation Metrics

The following results were obtained at a similarity threshold of 0.30.

| Metric | Result |
|---|---:|
| Macro Precision | 0.6667 |
| Macro Recall | 0.7417 |
| Macro F1-score | 0.7022 |
| Mean Reciprocal Rank (MRR) | 1.0000 |
| Negative Rejection Rate | 100% |

### Similarity Threshold Comparison

| Threshold | F1-score | Negative Rejection Rate |
|---|---:|---:|
| 0.25 | 0.7022 | 57.14% |
| 0.30 | 0.7022 | 100% |
| 0.38 | 0.5534 | 100% |
| 0.45 | 0.1818 | 100% |
| 0.50 | 0.1200 | 100% |

### Selected Retrieval Configuration

Based on the evaluation dataset, the selected retrieval configuration is:

- `top_k = 3`
- `min_similarity = 0.30`

This configuration maintains the same positive-query retrieval metrics as the 0.25 threshold while rejecting all seven negative queries in the evaluation dataset.

### Evaluation Limitations

Ground-truth relevance is currently assigned at the source-file level. All indexed chunks belonging to a labelled relevant file are treated as relevant.

This means the evaluation does not yet establish whether every retrieved chunk is individually relevant to a specific query.

The results represent an initial retrieval benchmark on a limited evaluation dataset and should not be interpreted as universal retrieval accuracy.

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Ambika-200/drift-sentinel.git
cd drift-sentinel
```

### 2. Create a Python Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Backend Dependencies

```bash
pip install fastapi uvicorn python-multipart chromadb sentence-transformers pytest
```

### 5. Start the Backend

From the project root directory:

```bash
python -m uvicorn main:app --reload
```

The backend runs at:

```text
http://127.0.0.1:8000
```

### 6. Open Swagger UI

Visit:

```text
http://127.0.0.1:8000/docs
```

Swagger UI allows you to explore and test the available backend API endpoints.

### 7. Start the React Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local Vite URL displayed in the terminal, usually:

```text
http://localhost:5173
```

## Running Automated Tests

From the project root directory, run:

```bash
python -m pytest -q
```

### Latest Confirmed Test Result

**91 passed, 2 warnings**

The automated test suite checks backend functionality, requirement analysis, retrieval behavior, evidence verification, and other implemented features.

## Project Status

| Component | Status |
|---|---|
| FastAPI Backend | Implemented |
| Requirement Analysis | Implemented |
| Source Code Scanning | Implemented |
| ZIP Project Upload | Implemented |
| ChromaDB Integration | Implemented |
| Semantic Retrieval | Implemented |
| Evidence Verification | Implemented |
| Risk Analysis | Implemented |
| Recovery Planning | Implemented |
| Project Analytics | Implemented |
| React Dashboard | Implemented |
| Retrieval Evaluation | Implemented |
| Automated Testing | 91 tests passed |
| Cloud Deployment | Pending |

## Future Enhancements

- Improve chunk-level relevance evaluation using manually labelled evidence.
- Strengthen code-level verification beyond heuristic checks.
- Add more diverse evaluation queries and test projects.
- Improve frontend error handling and user experience.
- Deploy the application to a cloud platform.
- Explore advanced change-impact analysis techniques.

## Repository

GitHub: https://github.com/Ambika-200/drift-sentinel

---

*Drift Sentinel is an academic and portfolio project exploring the application of Retrieval-Augmented Generation (RAG), semantic search, requirement traceability, and software project risk analysis.*