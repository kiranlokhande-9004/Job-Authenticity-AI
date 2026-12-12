
import { useState, useEffect } from "react";
import { AnimatePresence, motion } from "motion/react";

import {
  ShieldCheck,
  LayoutDashboard,
  ScanSearch,
  Clock3,
  ChartColumn,
  Info,
  Search,
  Bell,
  ArrowUpRight,
  FileText,
  Database,
  Cpu,
  CheckCircle2,
  ChevronRight,
  LockKeyhole
} from "lucide-react";

import DatasetInsights from "./DatasetInsights.jsx";
import "./App.css";

const API =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Analyze Job", icon: ScanSearch },
  { name: "History", icon: Clock3 },
  { name: "Dataset Insights", icon: ChartColumn },
  { name: "About", icon: Info }
];

function App() {
  const [activePage, setActivePage] = useState("Overview");

  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [description, setDescription] = useState("");

  const [message, setMessage] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);

  const handleAnalyze = async (e) => {
    e.preventDefault();

    if (description.trim().length < 30) {
      setMessage("Please enter a more complete job description.");
      return;
    }

    setIsAnalyzing(true);
    setMessage("");
    setAnalysisResult(null);

    try {
      const response = await fetch(`${API}/api/analyze`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          job_title: jobTitle,
          company_name: company,
          job_description: description
        })
      });

      const data = await response.json().catch(() => ({}));

      if (response.status === 503) {
        setMessage(
          data.detail?.message ||
          "Your submission was received. AI classification is pending."
        );
        return;
      }

      if (!response.ok) {
        setMessage(
          data.detail?.message ||
          "Unable to analyze this job posting."
        );
        return;
      }

      const prediction = String(data.prediction || "").toUpperCase();

      if (!["REAL", "FAKE"].includes(prediction)) {
        setMessage("Unexpected prediction returned by the backend.");
        return;
      }

      const score = data.score_percent;

      setAnalysisResult({
        prediction,
        scorePercent:
          typeof score === "number" &&
          Number.isFinite(score) &&
          score >= 0 &&
          score <= 100
            ? score
            : null,
        explanation: data.explanation || "No explanation available.",
        indicators: Array.isArray(data.indicators)
          ? data.indicators.filter(
              item => typeof item === "string"
            )
          : []
      });

    } catch (error) {
      console.error(error);
      setMessage("Cannot connect to the JobGuard AI backend.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const renderContent = () => {
    switch (activePage) {

      case "Overview":
        return (
          <div className="page-content">

            <div className="page-heading">
              <div>
                <span className="eyebrow">WORKSPACE</span>
                <h1>Overview</h1>
                <p>
                  Monitor your job authenticity analysis workspace.
                </p>
              </div>

              <button
                className="primary-button"
                onClick={() => setActivePage("Analyze Job")}
              >
                <ScanSearch size={17} />
                Analyze a job
              </button>
            </div>

            <DashboardStats />

            <section className="welcome-panel">

              <div className="welcome-copy">

                <span className="pill">
                  JOB AUTHENTICITY PLATFORM
                </span>

                <h2>
                  Make every
                  <br />
                  opportunity count.
                </h2>

                <p>
                  Evaluate job postings with an AI-powered
                  classification system designed to identify
                  potentially fraudulent recruitment opportunities.
                </p>

                <button
                  className="dark-button"
                  onClick={() => setActivePage("Analyze Job")}
                >
                  Start analyzing
                  <ArrowUpRight size={17} />
                </button>

              </div>

              <div className="process-card">

                <div className="process-heading">
                  <span>HOW IT WORKS</span>
                  <ShieldCheck size={21} />
                </div>

                {[
                  ["01", "Submit a job", "Enter the job posting details."],
                  ["02", "AI evaluation", "The trained model analyzes the text."],
                  ["03", "Get your result", "Review the authenticity prediction."]
                ].map(([number, title, detail]) => (
                  <div className="process-item" key={number}>
                    <span className="process-number">{number}</span>

                    <div>
                      <h4>{title}</h4>
                      <p>{detail}</p>
                    </div>

                    <ChevronRight size={17} />
                  </div>
                ))}

              </div>
            </section>

            <section className="bottom-panel">
              <div>
                <h3>Recent activity</h3>
                <p>
                  Your completed AI analyses will appear here.
                </p>
              </div>

              <div className="empty-state">
                <div className="empty-icon">
                  <FileText size={23} />
                </div>

                <h4>No completed analyses yet</h4>

                <p>
                  Submitted jobs are currently tracked in Analysis History.
                  Completed predictions will appear here after model integration.
                </p>

                <button
                  className="text-button"
                  onClick={() => setActivePage("History")}
                >
                  View history <ArrowUpRight size={15} />
                </button>
              </div>
            </section>

          </div>
        );

      case "Analyze Job":
        return (
          <div className="page-content">

            <div className="page-heading">
              <div>
                <span className="eyebrow">ANALYSIS WORKSPACE</span>
                <h1>Analyze a job</h1>
                <p>
                  Submit a job posting for authenticity evaluation.
                </p>
              </div>
            </div>

            <div className="analysis-layout">

              <form
                className="form-card"
                onSubmit={handleAnalyze}
              >

                <div className="section-heading">
                  <h3>Job information</h3>
                  <span>Required details</span>
                </div>

                <label>Job title</label>

                <input
                  value={jobTitle}
                  onChange={e => setJobTitle(e.target.value)}
                  placeholder="e.g. Software Developer Intern"
                />

                <label>Company name</label>

                <input
                  value={company}
                  onChange={e => setCompany(e.target.value)}
                  placeholder="Enter company name"
                />

                <label>Job description</label>

                <textarea
                  value={description}
                  onChange={e => setDescription(e.target.value)}
                  placeholder="Paste the complete job description here..."
                  rows={9}
                />

                <div className="input-footer">
                  <span>{description.length} characters</span>
                  <span>Provide as much context as possible.</span>
                </div>

                <button
                  className="primary-button submit-button"
                  type="submit"
                  disabled={isAnalyzing}
                >
                  {isAnalyzing ? "Connecting..." : "Analyze posting"}

                  {!isAnalyzing && (
                    <ArrowUpRight size={17} />
                  )}
                </button>

                {message && (
                  <div className="notice">
                    {message}
                  </div>
                )}

              </form>

              <aside className="information-card">

                <div className="info-icon">
                  <ShieldCheck size={25} />
                </div>

                <h3>About this analysis</h3>

                <p>
                  JobGuard AI uses a trained classification model
                  to evaluate submitted job descriptions.
                </p>

                <div className="info-divider" />

                <div className="info-row">
                  <CheckCircle2 size={17} />
                  <span>Text classification</span>
                </div>

                <div className="info-row">
                  <CheckCircle2 size={17} />
                  <span>Real vs fake detection</span>
                </div>

                <div className="info-row">
                  <LockKeyhole size={17} />
                  <span>Model integration pending</span>
                </div>

                <div className="pending-box">
                  <span className="status-dot" />
                  Model training in progress
                </div>

              </aside>

            </div>

            {analysisResult && (
              <motion.section
                className={`result-card ${
                  analysisResult.prediction === "REAL"
                    ? "result-real"
                    : "result-fake"
                }`}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
              >

                <div className="result-header">
                  <div>
                    <span className="eyebrow">
                      ANALYSIS COMPLETED
                    </span>

                    <h2>Job authenticity result</h2>

                    <p>
                      {jobTitle || "Job posting"} · {company || "Company not specified"}
                    </p>
                  </div>

                  <ShieldCheck size={30} />
                </div>

                <div className="prediction-box">
                  <span>MODEL CLASSIFICATION</span>

                  <h1>{analysisResult.prediction}</h1>

                  <p>
                    {analysisResult.prediction === "REAL"
                      ? "The model classified this posting as likely legitimate."
                      : "The model classified this posting as potentially fraudulent."}
                  </p>
                </div>

                {analysisResult.scorePercent !== null && (
                  <div className="score-section">
                    <div className="score-heading">
                      <span>Model score</span>

                      <strong>
                        {analysisResult.scorePercent.toFixed(1)}%
                      </strong>
                    </div>

                    <div className="score-track">
                      <div
                        className="score-fill"
                        style={{
                          width: `${analysisResult.scorePercent}%`
                        }}
                      />
                    </div>
                  </div>
                )}

                <div className="result-explanation">
                  <h3>Analysis explanation</h3>
                  <p>{analysisResult.explanation}</p>
                </div>

                {analysisResult.indicators.length > 0 && (
                  <div className="result-indicators">
                    <h3>Identified indicators</h3>

                    {analysisResult.indicators.map((item, index) => (
                      <div className="indicator-item" key={index}>
                        <CheckCircle2 size={16} />
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                )}

                <p className="result-disclaimer">
                  This automated classification does not independently
                  verify an employer or guarantee job authenticity.
                </p>

              </motion.section>
            )}

          </div>
        );

      case "History":
        return <HistoryPage />;

      case "Dataset Insights":
        return <DatasetInsights />;

      default:
        return (
          <div className="page-content">

            <PageHeading
              eyebrow="PROJECT INFORMATION"
              title="About JobGuard AI"
              subtitle="A job posting authenticity detection platform."
            />

            <section className="bottom-panel about-card">

              <ShieldCheck size={35} />

              <h2>JobGuard AI</h2>

              <p>
                An AI-powered application designed to help users
                distinguish legitimate job opportunities from
                potentially fraudulent job postings.
              </p>

              <div className="info-divider" />

              <p><strong>Frontend:</strong> React + Vite</p>
              <p><strong>UI:</strong> Tailwind CSS + Motion</p>
              <p><strong>Backend:</strong> Python + FastAPI</p>
              <p><strong>Database:</strong> SQLite</p>
              <p><strong>Model:</strong> Adaption Labs AutoScientist</p>

            </section>

          </div>
        );
    }
  };

  return (
    <div className="app-shell">

      <aside className="sidebar">

        <div className="brand">

          <div className="brand-icon">
            <ShieldCheck size={22} />
          </div>

          <div>
            <h2>JobGuard<span>.</span></h2>
            <p>AUTHENTICITY PLATFORM</p>
          </div>

        </div>

        <div className="workspace-label">
          WORKSPACE
        </div>

        <nav className="navigation">

          {navigation.map(item => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => {
                  setActivePage(item.name);
                  setMessage("");
                }}
              >

                <Icon size={19} strokeWidth={1.8} />

                <span>{item.name}</span>

                {activePage === item.name && (
                  <motion.div
                    layoutId="active-indicator"
                    className="active-indicator"
                  />
                )}

              </button>
            );
          })}

        </nav>

        <div className="sidebar-bottom">

          <div className="model-card">

            <div className="model-card-icon">
              <Cpu size={18} />
            </div>

            <div>
              <h4>AI Model</h4>
              <p>
                <span className="status-dot" />
                Training in progress
              </p>
            </div>

          </div>

          <div className="profile">
            <div className="avatar">K</div>

            <div>
              <h4>Kiran Lokhande</h4>
              <p>Project workspace</p>
            </div>
          </div>

        </div>

      </aside>

      <main className="main-area">

        <header className="topbar">

          <div className="breadcrumbs">
            Workspace
            <ChevronRight size={14} />
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-actions">

            <div className="search-box">
              <Search size={17} />
              <span>Search workspace</span>
              <kbd>Ctrl K</kbd>
            </div>

            <button
              className="icon-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
            </button>

            <div className="avatar small-avatar">K</div>

          </div>

        </header>

        <AnimatePresence mode="wait">

          <motion.div
            key={activePage}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -5 }}
            transition={{ duration: 0.2 }}
          >
            {renderContent()}
          </motion.div>

        </AnimatePresence>

        <footer className="app-footer">
          <span>Copyright 2026 JobGuard AI</span>
          <span>Designed for safer job discovery.</span>
        </footer>

      </main>

    </div>
  );
}

function DashboardStats() {

  const [stats, setStats] = useState({
    submitted_jobs: 0,
    total_analyses: 0,
    real_count: 0,
    fake_count: 0
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {

    let cancelled = false;

    async function loadStats() {
      try {
        const response = await fetch(`${API}/api/stats`);

        if (!response.ok) {
          throw new Error("Unable to load dashboard statistics.");
        }

        const data = await response.json();

        if (!cancelled) {
          setStats(data);
        }

      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadStats();

    return () => {
      cancelled = true;
    };

  }, []);

  return (
    <>
      <div className="stats-grid">

        <StatCard
          icon={ScanSearch}
          label="Jobs submitted"
          value={loading ? "..." : stats.submitted_jobs}
          note="Descriptions received by backend"
        />

        <StatCard
          icon={CheckCircle2}
          label="Legitimate jobs"
          value={loading ? "..." : stats.real_count}
          note="Completed REAL predictions"
        />

        <StatCard
          icon={ShieldCheck}
          label="Suspicious jobs"
          value={loading ? "..." : stats.fake_count}
          note="Completed FAKE predictions"
        />

      </div>

      {error && <div className="notice">{error}</div>}
    </>
  );
}

function StatCard({ icon: Icon, label, value, note }) {
  return (
    <motion.div
      className="stat-card"
      whileHover={{ y: -3 }}
      transition={{ duration: 0.2 }}
    >
      <div className="stat-top">
        <span>{label}</span>
        <Icon size={19} />
      </div>

      <h2>{value}</h2>
      <p>{note}</p>
    </motion.div>
  );
}

function PageHeading({ eyebrow, title, subtitle }) {
  return (
    <div className="page-heading">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
    </div>
  );
}

function EmptyState({ title, description }) {
  return (
    <div className="empty-state standalone-empty">
      <div className="empty-icon">
        <FileText size={23} />
      </div>

      <h4>{title}</h4>
      <p>{description}</p>
    </div>
  );
}

function HistoryPage() {

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {

    async function loadSubmissions() {
      try {
        const response = await fetch(`${API}/api/submissions`);

        if (!response.ok) {
          throw new Error("Unable to load submitted jobs.");
        }

        const data = await response.json();
        setItems(data);

      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadSubmissions();

  }, []);

  return (
    <div className="page-content">

      <PageHeading
        eyebrow="YOUR ACTIVITY"
        title="Analysis history"
        subtitle="Track your submitted job postings and their status."
      />

      <div className="history-summary">

        <div>
          <span>Total submissions</span>
          <h2>{items.length}</h2>
        </div>

        <div>
          <span>Pending analysis</span>
          <h2>
            {items.filter(
              item => item.status === "Pending Analysis"
            ).length}
          </h2>
        </div>

      </div>

      {loading && <p>Loading submissions...</p>}

      {error && <div className="notice">{error}</div>}

      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="No submissions yet"
          description="Your submitted job postings will appear here."
        />
      )}

      {!loading && items.length > 0 && (
        <div className="history-list">

          {items.map(item => (
            <div className="history-row" key={item.id}>

              <div className="history-icon">
                <FileText size={21} />
              </div>

              <div className="history-details">
                <h3>{item.job_title || "Untitled job"}</h3>

                <p>
                  {item.company_name || "Company not specified"}
                </p>

                <span>
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </div>

              <span className="pending-status">
                {item.status}
              </span>

            </div>
          ))}

        </div>
      )}

    </div>
  );
}

export default App;