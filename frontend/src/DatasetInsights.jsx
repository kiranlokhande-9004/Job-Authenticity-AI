import { useEffect, useState } from "react";
import {
  Database,
  CheckCircle2,
  ShieldAlert,
  FileCheck,
  RefreshCw,
  BarChart3,
  Activity
} from "lucide-react";

import "./DatasetInsights.css";
const API_BASE =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function MetricCard({ icon: Icon, title, value, description }) {
  return (
    <div className="di-card">
      <div className="di-card-top">
        <span>{title}</span>
        <Icon size={19} />
      </div>

      <h2>{value}</h2>
      <p>{description}</p>
    </div>
  );
}

function KeywordList({ items = [] }) {
  const maximum = Math.max(
    ...items.map(item => item.count),
    1
  );

  if (items.length === 0) {
    return <p className="di-empty">No keyword data available.</p>;
  }

  return (
    <div className="di-keywords">
      {items.map(item => (
        <div className="di-keyword" key={item.word}>
          <div className="di-keyword-label">
            <span>{item.word}</span>
            <strong>{item.count}</strong>
          </div>

          <div className="di-track">
            <div
              className="di-fill"
              style={{
                width: `${item.count / maximum * 100}%`
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function DatasetInsights() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadInsights() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_BASE}/api/dataset-insights`
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || "Unable to load dataset insights."
        );
      }

      setData(result);

    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadInsights();
  }, []);

  if (loading) {
    return (
      <div className="page-content">
        <h2>Loading dataset insights...</h2>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-content">
        <h1>Dataset Insights</h1>

        <div className="notice">
          {error}
        </div>

        <button
          className="primary-button"
          onClick={loadInsights}
        >
          <RefreshCw size={16} />
          Retry
        </button>
      </div>
    );
  }

  const {
    summary,
    class_distribution,
    quality,
    top_keywords
  } = data;

  return (
    <div className="page-content">

      <div className="page-heading">
        <div>
          <span className="eyebrow">DATA INTELLIGENCE</span>

          <h1>Dataset Insights</h1>

          <p>
            Explore the quality and distribution of your job
            classification dataset.
          </p>
        </div>

        <button
          className="primary-button"
          onClick={loadInsights}
        >
          <RefreshCw size={15} />
          Refresh data
        </button>
      </div>

      <div className="di-source">
        <Database size={16} />
        <span>Source dataset:</span>
        <strong>{data.dataset_name}</strong>
      </div>

      <div className="di-grid">

        <MetricCard
          icon={Database}
          title="Total records"
          value={summary.total_records.toLocaleString()}
          description="Total CSV records"
        />

        <MetricCard
          icon={CheckCircle2}
          title="Real postings"
          value={summary.real_count.toLocaleString()}
          description="REAL-labelled examples"
        />

        <MetricCard
          icon={ShieldAlert}
          title="Fake postings"
          value={summary.fake_count.toLocaleString()}
          description="FAKE-labelled examples"
        />

        <MetricCard
          icon={FileCheck}
          title="Average text length"
          value={Math.round(
            summary.average_posting_chars
          ).toLocaleString()}
          description="Characters per posting"
        />

      </div>

      <div className="di-section-grid">

        <section className="di-panel">

          <div className="di-panel-heading">
            <div>
              <h3>Class distribution</h3>
              <p>REAL versus FAKE classification.</p>
            </div>

            <BarChart3 size={20} />
          </div>

          {["real", "fake"].map(label => (
            <div key={label}>
              <div className="di-distribution-label">
                <span>{label.toUpperCase()}</span>

                <strong>
                  {class_distribution[label].percentage}%
                </strong>
              </div>

              <div className="di-track">
                <div
                  className={`di-fill ${label}-fill`}
                  style={{
                    width: `${class_distribution[label].percentage}%`
                  }}
                />
              </div>

              <div className="di-count">
                {class_distribution[label].count.toLocaleString()} records
              </div>
            </div>
          ))}

        </section>

        <section className="di-panel">

          <div className="di-panel-heading">
            <div>
              <h3>Dataset quality</h3>
              <p>Structural quality checks.</p>
            </div>

            <Activity size={20} />
          </div>

          <div className="di-quality-row">
            <span>Missing rows</span>
            <strong>{quality.missing_rows}</strong>
          </div>

          <div className="di-quality-row">
            <span>Duplicate descriptions</span>
            <strong>{quality.duplicate_rows}</strong>
          </div>

          <div className="di-quality-row">
            <span>Unknown labels</span>
            <strong>{quality.unknown_labels}</strong>
          </div>

          <div className="di-quality-note">
            These checks assess dataset structure. They do not
            independently verify the correctness of labels.
          </div>

        </section>

      </div>

      <div className="di-section-grid">

        <section className="di-panel">
          <h3>Frequent terms — REAL</h3>

          <p>
            Frequently occurring terms in legitimate-labelled postings.
          </p>

          <KeywordList items={top_keywords.real} />
        </section>

        <section className="di-panel">
          <h3>Frequent terms — FAKE</h3>

          <p>
            Frequently occurring terms in fake-labelled postings.
          </p>

          <KeywordList items={top_keywords.fake} />
        </section>

      </div>

      <div className="di-disclaimer">
        Keyword frequency describes patterns in the dataset.
        It does not independently establish whether an employer
        or job posting is fraudulent.
      </div>

    </div>
  );
}