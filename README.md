# Drift Sentinel
### AI-Powered Software Requirement and Project Risk Analysis Platform

Drift Sentinel is an AI-powered software project analysis platform designed to analyze software requirements and source code to identify potential implementation gaps, requirement quality issues, and project risks.

It combines rule-based analysis with Retrieval-Augmented Generation (RAG) techniques to retrieve semantically relevant code evidence for software requirements.

The platform helps developers understand how software requirements relate to the actual source code and identify areas that may require further validation.

## 🎥 Project Demo

[▶ Watch the Drift Sentinel Demo](demo/drift-sentinel-demo.mp4)

## 📸 Application Screenshots

### 1. Dashboard
![Drift Sentinel Dashboard](screenshots/Dashboard.png)

### 2. Requirement Analysis
![Requirement Analysis](screenshots/requirements.png)

### 3. Evidence Tracing
![Evidence Tracing](screenshots/evidence.png)

### 4. Project Analytics
![Project Analytics](screenshots/Analysis.png)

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
15. **Retrieval Evaluation** – Compares semantic, BM25, and hybrid retrieval using Precision, Recall, F1-score, MRR, and negative-query rejection.
16. **BM25 Lexical Retrieval** – Supports experimental keyword-based evidence retrieval.
17. **Hybrid Retrieval Evaluation** – Compares semantic and lexical rankings using Reciprocal Rank Fusion.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, Vite |
| API Testing | Swagger UI |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Semantic Similarity | Sentence Transformers |
| Lexical Retrieval | rank-bm25 (BM25Okapi) |
| Rank Fusion | Reciprocal Rank Fusion (RRF) |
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

Drift Sentinel includes a reproducible benchmark comparing three retrieval approaches:

- **Semantic retrieval:** Uses sentence-transformer embeddings and ChromaDB similarity search.
- **BM25 retrieval:** Uses lexical matching with BM25Okapi.
- **Hybrid retrieval:** Combines semantic and BM25 rankings using Reciprocal Rank Fusion (RRF).

All methods use the same evaluation dataset and project-scoped evidence collection.

### Evaluation Setup

| Configuration | Value |
|---|---|
| Embedding model | sentence-transformers/all-MiniLM-L6-v2 |
| Vector database | ChromaDB |
| Evaluation queries | 20 |
| Positive queries | 12 |
| Negative queries | 8 |
| Expected relevant evidence chunks | 18 |
| Retrieval depth | Top-K = 3 |
| Semantic and hybrid thresholds | 0.25, 0.30, 0.38, 0.45, 0.50 |

The experiment runner evaluates 11 configurations: five semantic, one BM25, and five hybrid configurations.

### Evaluation Metrics

- Precision@3 and Recall@3 measure retrieval relevance and coverage.
- Macro F1@3 balances precision and recall.
- Mean Reciprocal Rank (MRR) measures the ranking position of the first relevant result.
- Negative rejection rate measures how often queries without relevant evidence return no results.

### Retrieval Method Comparison

Results after the intent-classification corrections:

| Method | Configuration | Macro F1@3 | MRR | Negative Rejection |
|---|---|---:|---:|---:|
| Semantic | Threshold 0.30 | 0.5122 | 0.7361 | 62.50% |
| BM25 | No similarity threshold | 0.2456 | 0.3333 | 0.00% |
| Hybrid | Threshold 0.30 | 0.4010 | 0.5694 | 62.50% |

At semantic threshold 0.30, the additional metrics are:

| Metric | Result |
|---|---:|
| Macro Precision@3 | 0.3889 |
| Macro Recall@3 | 0.7500 |
| Macro F1@3 | 0.5122 |
| MRR | 0.7361 |
| Negative Rejection Rate | 62.50% |

### Semantic Similarity Threshold Comparison

| Threshold | Macro F1@3 | MRR | Negative Rejection |
|---|---:|---:|---:|
| 0.25 | 0.5122 | 0.7361 | 50.00% |
| 0.30 | 0.5122 | 0.7361 | 62.50% |
| 0.38 | 0.4685 | 0.7083 | 100.00% |
| 0.45 | 0.4010 | 0.7083 | 100.00% |
| 0.50 | 0.1786 | 0.3333 | 100.00% |

### Selected Retrieval Configuration

The current production default remains:

- `top_k = 3`
- `min_similarity = 0.30`

On this dataset, threshold 0.30 provides a stronger balance of F1 and MRR than the stricter thresholds. Threshold 0.38 rejects all negative queries, but reduces positive-query retrieval performance.

Semantic retrieval remains the production default because it achieved the strongest overall F1 and MRR among the tested approaches.

Hybrid retrieval can retrieve useful evidence in individual cases, but did not outperform semantic retrieval overall. The current hybrid implementation also applies a semantic relevance gate, so BM25-only candidates are excluded.

### Evaluation Limitations

- The benchmark contains only 20 queries and is based on one indexed sample project.
- Ground-truth relevance is labelled at the evidence-chunk level, with 18 expected relevant chunk IDs.
- The negative-query rejection rate is based on only eight negative queries.
- Results should not be interpreted as universal retrieval accuracy.
- Retrieved evidence indicates potential implementation evidence, not proof of functional correctness.
- The BM25 and hybrid results are experimental comparisons, not a claim that either method is superior to semantic retrieval.

### Experiment Artifacts

The repository includes:

- `evaluate_retrieval.py` - semantic baseline evaluator.
- `evaluate_retrieval_experiments.py` - comparative experiment runner.
- `semantic_baseline_results.json` - original semantic baseline report.
- `retrieval_experiment_results.json` - latest comparative experiment results.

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
pip install -r requirements.txt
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

**107 passed, 1 warning**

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
| Automated Testing | 107 tests passed |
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
