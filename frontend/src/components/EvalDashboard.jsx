import { useEffect, useState } from "react";
import { fetchEvalResults } from "../services/api";

function formatPct(value) {
  if (typeof value !== "number") return "—";
  return `${Math.round(value * 100)}%`;
}

export default function EvalDashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetchEvalResults()
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <section className="dashboard-card">
        <p className="header-subtitle">Loading evaluation metrics...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="dashboard-card">
        <div className="error-banner">{error}</div>
      </section>
    );
  }

  if (!data?.available) {
    return (
      <section className="dashboard-card">
        <h2 className="header-title">Evaluation Dashboard</h2>
        <p className="header-subtitle">
          No evaluation report found yet. Run{" "}
          <code>python backend/app/evaluation/run_eval.py</code> to generate metrics.
        </p>
      </section>
    );
  }

  const m = data.metrics || {};

  return (
    <section className="dashboard-card">
      <div>
        <h2 className="header-title">Evaluation Dashboard</h2>
        <p className="header-subtitle">
          Last run: {data.timestamp ? new Date(data.timestamp).toLocaleString() : "—"} (
          {m.total_questions || 0} questions)
        </p>
      </div>

      <div className="metrics-grid">
        <div className="metric-box">
          <div className="metric-label">Precision@4</div>
          <div className="metric-value">{formatPct(m.precision_at_4)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Recall@4</div>
          <div className="metric-value">{formatPct(m.recall_at_4)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">MRR</div>
          <div className="metric-value">
            {typeof m.mrr === "number" ? m.mrr.toFixed(2) : "—"}
          </div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Answer Correctness</div>
          <div className="metric-value">{formatPct(m.answer_correctness)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Citation Accuracy</div>
          <div className="metric-value">{formatPct(m.citation_accuracy)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Groundedness</div>
          <div className="metric-value">{formatPct(m.groundedness_rate)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Hallucination Rate</div>
          <div className="metric-value">{formatPct(m.hallucination_rate)}</div>
        </div>
        <div className="metric-box">
          <div className="metric-label">Avg Latency</div>
          <div className="metric-value">
            {typeof m.avg_latency_ms === "number"
              ? `${Math.round(m.avg_latency_ms)} ms`
              : "—"}
          </div>
        </div>
      </div>

      <div className="eval-table-wrap">
        <table className="eval-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Category</th>
              <th>Question</th>
              <th>Grounded</th>
              <th>P@4</th>
              <th>MRR</th>
              <th>Latency</th>
            </tr>
          </thead>
          <tbody>
            {(data.details || []).map((row) => (
              <tr key={row.id}>
                <td>{row.id}</td>
                <td>{row.category}</td>
                <td>{row.question}</td>
                <td>
                  <span className={`badge ${row.grounded ? "grounded" : "ungrounded"}`}>
                    {row.grounded ? "Yes" : "No"}
                  </span>
                </td>
                <td>{formatPct(row.precision_at_4)}</td>
                <td>{typeof row.mrr === "number" ? row.mrr.toFixed(2) : "—"}</td>
                <td>{Math.round(row.latency_ms || 0)} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}