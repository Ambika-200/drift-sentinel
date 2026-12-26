
import { useState } from 'react'
import './App.css'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const API_URL = `${API_BASE_URL.replace(/\/$/, '')}/trace-project-zip`
function App() {
  const [requirementsFile, setRequirementsFile] = useState(null)
  const [projectZip, setProjectZip] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [results, setResults] = useState(null)
  const [activePage, setActivePage] = useState('Overview')

  async function analyzeProject(event) {
    event.preventDefault()
    setError('')
    setResults(null)

    if (!requirementsFile || !projectZip) {
      setError(
        'Please select both a requirements .txt file and a source-code .zip file.'
      )
      return
    }

    const formData = new FormData()
    formData.append('file', requirementsFile)
    formData.append('project_zip', projectZip)

    setLoading(true)

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Project analysis failed.')
      }

      setResults(data)
      setActivePage('Analysis Results')
    } catch (err) {
      setError(
        err.message.includes('Failed to fetch')
          ? 'Cannot connect to the backend. Make sure your FastAPI server is running at http://127.0.0.1:8000.'
          : err.message
      )
    } finally {
      setLoading(false)
    }
  }

  const coverage = results?.coverage_analysis || {}
  const categoryCounts = coverage.category_counts || {}
  const ingestion = results?.ingestion_summary || {}
  const assessments = results?.combined_assessment || []

  const stats = [
    {
      label: 'Requirements',
      value: results?.total_requirements ?? '—',
      icon: '▤',
      color: 'purple',
    },
    {
      label: 'Source files',
      value: results?.total_source_files ?? '—',
      icon: '⌘',
      color: 'blue',
    },
    {
      label: 'Potential evidence',
      value: categoryCounts.potential_evidence ?? '—',
      icon: '◈',
      color: 'green',
    },
    {
      label: 'Needs validation',
      value: categoryCounts.insufficient_evidence ?? '—',
      icon: '◎',
      color: 'orange',
    },
  ]

  const analyticsCategories = [
    {
      label: 'Potential evidence',
      value: Number(categoryCounts.potential_evidence || 0),
      color: 'potential',
    },
    {
      label: 'Insufficient evidence',
      value: Number(categoryCounts.insufficient_evidence || 0),
      color: 'insufficient',
    },
    {
      label: 'Keyword-only matches',
      value: Number(categoryCounts.keyword_only_matches || 0),
      color: 'keyword',
    },
    {
      label: 'No evidence',
      value: Number(categoryCounts.no_evidence || 0),
      color: 'none',
    },
  ]

  const maxCategoryCount = Math.max(
    Number(results?.total_requirements || 0),
    1
  )

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">D</div>

          <div>
            <h2>Drift Sentinel</h2>
            <span>PROJECT INTELLIGENCE</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="navigation">
          {[
            ['Overview', '◫'],
            ['Analysis Results', '⌕'],
          ].map(([name, icon]) => (
            <button
              key={name}
              className={`nav-item ${activePage === name ? 'active' : ''}`}
              onClick={() => setActivePage(name)}
            >
              <span>{icon}</span>
              {name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="backend-status">
            <span className="status-dot" />

            <div>
              <strong>Drift Sentinel API</strong>
              <small>Backend connection</small>
            </div>
          </div>

          <p>AI-powered requirement intelligence</p>
          <span className="version">VERSION 1.0.0</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace /</span>
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-right">
            <span className="environment">● LOCAL ENVIRONMENT</span>
            <div className="avatar">DS</div>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-section">
            <div>
              <span className="eyebrow">
                PROJECT INTELLIGENCE PLATFORM
              </span>

              <h1>
                {activePage === 'Overview'
                  ? 'Project Overview'
                  : 'Analysis Results'}
              </h1>

              <p>
                Analyze software requirements, discover code evidence and
                identify potential project risks.
              </p>
            </div>

            <div className="date-chip">✦ AI + RAG ANALYSIS</div>
          </section>

          <section className="stats-grid">
            {stats.map((stat) => (
              <article className="stat-card" key={stat.label}>
                <div className="stat-top">
                  <span>{stat.label}</span>

                  <div className={`stat-icon ${stat.color}`}>
                    {stat.icon}
                  </div>
                </div>

                <h2>{stat.value}</h2>

                <small>
                  {results
                    ? 'Latest project analysis'
                    : 'Waiting for analysis'}
                </small>
              </article>
            ))}
          </section>

          <section className="workspace-grid">
            <div className="panel upload-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">GET STARTED</span>
                  <h2>Analyze your project</h2>

                  <p>
                    Upload your requirements and source-code project.
                  </p>
                </div>

                <div className="heading-icon">↗</div>
              </div>

              <form onSubmit={analyzeProject}>
                <label className="upload-label">
                  01 — REQUIREMENTS DOCUMENT
                </label>

                <label className="file-drop">
                  <input
                    type="file"
                    accept=".txt,text/plain"
                    onChange={(event) =>
                      setRequirementsFile(
                        event.target.files[0] || null
                      )
                    }
                  />

                  <span className="file-icon">▤</span>

                  <strong>
                    {requirementsFile
                      ? requirementsFile.name
                      : 'Choose requirements file'}
                  </strong>

                  <small>
                    {requirementsFile
                      ? 'Requirements file selected'
                      : 'Upload your .txt SRS requirements document'}
                  </small>

                  <span className="browse-text">
                    {requirementsFile ? 'CHANGE FILE' : 'BROWSE FILES'}
                  </span>
                </label>

                <label className="upload-label">
                  02 — SOURCE CODE PROJECT
                </label>

                <label className="file-drop">
                  <input
                    type="file"
                    accept=".zip,application/zip"
                    onChange={(event) =>
                      setProjectZip(event.target.files[0] || null)
                    }
                  />

                  <span className="file-icon blue-icon">⌘</span>

                  <strong>
                    {projectZip
                      ? projectZip.name
                      : 'Choose source-code ZIP'}
                  </strong>

                  <small>
                    {projectZip
                      ? 'Source-code archive selected'
                      : 'Upload a .zip containing your project source files'}
                  </small>

                  <span className="browse-text">
                    {projectZip ? 'CHANGE FILE' : 'BROWSE FILES'}
                  </span>
                </label>

                {error && (
                  <div className="error-message">⚠ {error}</div>
                )}

                <button
                  className="analyze-button"
                  type="submit"
                  disabled={loading}
                >
                  {loading ? 'Analyzing project...' : '✦ Analyze Project'}

                  {!loading && <span>→</span>}
                </button>

                <p className="upload-note">
                  Supports .txt requirements and .zip source-code archives.
                </p>
              </form>
            </div>

            <div className="right-column">
              <div className="panel workflow-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">HOW IT WORKS</span>
                    <h2>Analysis pipeline</h2>
                  </div>
                </div>

                <div className="pipeline">
                  {[
                    [
                      '01',
                      'Document ingestion',
                      'Extract software requirements',
                    ],
                    [
                      '02',
                      'Source code scanning',
                      'Identify supported project files',
                    ],
                    [
                      '03',
                      'RAG retrieval',
                      'Retrieve semantically relevant evidence',
                    ],
                    [
                      '04',
                      'Evidence assessment',
                      'Classify potential implementation evidence',
                    ],
                  ].map(([number, title, description], index) => (
                    <div className="pipeline-step" key={number}>
                      <div className="step-number">{number}</div>

                      <div>
                        <strong>{title}</strong>
                        <p>{description}</p>
                      </div>

                      {index !== 3 && <div className="step-line" />}
                    </div>
                  ))}
                </div>
              </div>

              <div className="insight-card">
                <div className="insight-symbol">✧</div>

                <div>
                  <span>INTELLIGENCE ENGINE</span>
                  <h3>Evidence, not assumptions.</h3>

                  <p>
                    Semantic retrieval identifies relevant code. Evidence
                    verification helps distinguish meaningful candidates
                    from insufficient matches.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {results && (
            <section className="panel results-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">LATEST ANALYSIS</span>
                  <h2>Requirement assessment</h2>

                  <p>
                    {results.requirements_filename} ·{' '}
                    {results.project_filename}
                  </p>
                </div>

                <span className="result-badge">
                  ANALYSIS COMPLETE
                </span>
              </div>

              {/* Coverage summary */}

              <div className="coverage-strip">
                <div>
                  <span>Potential coverage</span>

                  <strong>
                    {coverage.potential_coverage_percentage ?? 0}%
                  </strong>
                </div>

                <div className="coverage-bar">
                  <div
                    style={{
                      width: `${Math.min(
                        100,
                        Math.max(
                          0,
                          Number(
                            coverage.potential_coverage_percentage
                          ) || 0
                        )
                      )}%`,
                    }}
                  />
                </div>

                <small>
                  Based on requirements classified as potential
                  implementation evidence. This is not proof of correctness.
                </small>
              </div>

              {/* Analytics Dashboard */}

              <div className="analytics-section">
                <div className="analytics-heading">
                  <div>
                    <span className="section-kicker">PROJECT INSIGHTS</span>
                    <h2>Analytics Overview</h2>

                    <p>
                      A breakdown of requirement evidence and project ingestion.
                    </p>
                  </div>
                </div>

                <div className="analytics-summary-grid">
                  <div className="analytics-card">
                    <span>Total requirements</span>
                    <h3>{results.total_requirements ?? 0}</h3>
                    <small>Requirements analyzed</small>
                  </div>

                  <div className="analytics-card">
                    <span>Source files scanned</span>

                    <h3>
                      {ingestion.total_files ??
                        results.total_source_files ??
                        0}
                    </h3>

                    <small>Supported source files</small>
                  </div>

                  <div className="analytics-card">
                    <span>RAG chunks created</span>
                    <h3>{ingestion.total_chunks ?? 0}</h3>
                    <small>Code segments indexed</small>
                  </div>

                  <div className="analytics-card">
                    <span>Potential coverage</span>

                    <h3>
                      {Number(
                        coverage.potential_coverage_percentage || 0
                      ).toFixed(1)}%
                    </h3>

                    <small>Potential evidence classification</small>
                  </div>
                </div>

                <div className="analytics-chart-card">
                  <div className="chart-heading">
                    <div>
                      <h3>Requirement Evidence Distribution</h3>
                      <p>Classification of analyzed requirements</p>
                    </div>

                    <span className="chart-total">
                      {results.total_requirements} Total
                    </span>
                  </div>

                  <div className="distribution-list">
                    {analyticsCategories.map((category) => {
                      const percentage =
                        (category.value / maxCategoryCount) * 100

                      return (
                        <div
                          className="distribution-item"
                          key={category.label}
                        >
                          <div className="distribution-info">
                            <span>{category.label}</span>
                            <strong>{category.value}</strong>
                          </div>

                          <div className="distribution-track">
                            <div
                              className={`distribution-fill ${category.color}`}
                              style={{
                                width: `${percentage}%`,
                              }}
                            />
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              </div>

              {/* Requirement assessment and evidence details */}

              <div className="assessment-list">
                {assessments.map((item) => {
                  const ragEvidence = item.rag_evidence || []
                  const ruleMatches = item.rule_based_matches || []
                  const combined = item.combined_verification || {}

                  const requirementStatus =
                    combined.classification === 'Potential Evidence'
                      ? 'Potential Implementation Evidence Found'
                      : item.assessment ||
                        combined.classification ||
                        'Needs Validation'

                  return (
                    <article
                      className="assessment-card"
                      key={item.requirement_id}
                    >
                      <div className="assessment-item">
                        <div className="assessment-id">
                          {item.requirement_id}
                        </div>

                        <div className="assessment-description">
                          <strong>{item.description}</strong>

                          <span>
                            {ragEvidence.length} RAG evidence results ·{' '}
                            {ruleMatches.length} rule-based matches
                          </span>
                        </div>

                        <div className="assessment-status">
                          {requirementStatus}
                        </div>
                      </div>

                      {/* Requirement-level combined verification */}

                      {combined.classification && (
                        <div className="verification-details">
                          <strong>
                            Requirement-level verification:{' '}
                            {combined.classification}
                          </strong>

                          <p>
                            {combined.reason ||
                              'Assessment based on the combined retrieved code evidence.'}
                          </p>

                          {combined.total_checks !== undefined && (
                            <p>
                              Checks passed: {combined.passed_count ?? 0} /{' '}
                              {combined.total_checks}
                            </p>
                          )}
                        </div>
                      )}

                      {/* Retrieved RAG evidence fragments */}

                      {ragEvidence.length > 0 && (
                        <div className="evidence-group">
                          <h3>RAG Retrieved Evidence</h3>

                          <p>
                            These are individual code fragments retrieved by
                            semantic search. The requirement-level verification
                            above considers the combined retrieved evidence.
                          </p>

                          {ragEvidence.map((evidence, index) => (
                            <div
                              className="evidence-card"
                              key={evidence.evidence_id || index}
                            >
                              <div className="evidence-meta">
                                <strong>{evidence.file}</strong>

                                <span>{evidence.language}</span>

                                <span>
                                  Lines {evidence.start_line}–
                                  {evidence.end_line}
                                </span>

                                <span>
                                  {(
                                    Number(evidence.similarity_score) * 100
                                  ).toFixed(2)}
                                  % similarity
                                </span>
                              </div>

                              <pre className="evidence-code">
                                <code>{evidence.code}</code>
                              </pre>

                              {evidence.verification && (
                                <div className="verification-details">
                                  <strong>
                                    Individual fragment check
                                  </strong>

                                  <p>
                                    {evidence.verification.reason ||
                                      'This check evaluates this code fragment independently.'}
                                  </p>

                                  <small>
                                    Fragment classification:{' '}
                                    {evidence.verification.classification ||
                                      'Not assessed'}
                                    . This is not the final requirement verdict.
                                  </small>
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Rule-based matches */}

                      {ruleMatches.length > 0 && (
                        <div className="evidence-group">
                          <h3>Rule-Based Matches</h3>

                          {ruleMatches.map((match, index) => (
                            <div
                              className="evidence-card"
                              key={`${match.file}-${index}`}
                            >
                              <div className="evidence-meta">
                                <strong>{match.file}</strong>

                                <span>{match.language}</span>

                                <span>
                                  Keywords:{' '}
                                  {(match.matched_keywords || []).join(', ')}
                                </span>
                              </div>

                              {(match.evidence_snippets || []).map(
                                (snippet, snippetIndex) => (
                                  <div
                                    className="rule-snippet"
                                    key={snippetIndex}
                                  >
                                    <span>
                                      Line {snippet.line_number}
                                    </span>

                                    <pre className="evidence-code">
                                      <code>{snippet.content}</code>
                                    </pre>
                                  </div>
                                )
                              )}
                            </div>
                          ))}
                        </div>
                      )}

                      {ragEvidence.length === 0 &&
                        ruleMatches.length === 0 && (
                          <p className="no-evidence">
                            No relevant code evidence was retrieved for
                            this requirement.
                          </p>
                        )}
                    </article>
                  )
                })}
              </div>
            </section>
          )}

          <footer className="footer">
            <span>DRIFT SENTINEL © 2026</span>
            <span>BUILT FOR SOFTWARE PROJECT INTELLIGENCE</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
