import React, { useState } from "react";
import Modal from "../common/Modal";
import "./ResultsPanel.css";

function decorateCircuit(ascii) {
  if (!ascii) return "";
  const gateRegex = /\b(H|RY|RZ|RX|CX|CZ|U3|M)\b/g;
  return ascii.replace(gateRegex, (match) =>
    `<span class="gate">${match}</span>`
  );
}

export default function ResultsPanel({ result }) {
  // Handle two shapes:
  // 1) Direct result object (metrics, plots, ...)
  // 2) Job response: { status, job: {...}, result: {...} }
  let r = null;
  let jobError = null;
  if (!result) r = null;
  else if (result.result !== undefined || result.job !== undefined) {
    // job response
    r = result.result || null;
    jobError = result.job?.error || null;
  } else if (result.status === "accepted" || result.job_id) {
    // initial POST response before job completes (contains job_id/status)
    r = null;
  } else {
    r = result?.data || result;
  }

  const [showLoss, setShowLoss] = useState(false);
  const [showConfusion, setShowConfusion] = useState(false);
  const [showCircuit, setShowCircuit] = useState(false);

  if (!r) {
    // If jobError exists, show it so UI doesn't remain blank
    if (jobError) {
      return (
        <div className="results-panel">
          <h2>Results</h2>
          <div className="summary-card">
            <h3>Job Error</h3>
            <p style={{ color: "#ff6b6b" }}>{jobError}</p>
          </div>
        </div>
      );
    }
    return <p>No results yet</p>;
  }

  // Defensive: handle missing metrics/plots
  const metrics = r?.metrics || null;
  const plots = r?.plots || null;

  return (
    <div className="results-panel">
      <h2>Results</h2>

      {/* Summary Metrics */}
      <div className="summary-card">
        <h3>Summary Metrics</h3>
        <div className="metrics-grid">
          <Metric label="Accuracy" value={metrics.accuracy} />
          <Metric label="Precision" value={metrics.precision} />
          <Metric label="Recall" value={metrics.recall} />
          <Metric label="F1 Score" value={metrics.f1} />
        </div>
      </div>

      {/* Popup Buttons */}
      <div className="button-group">
        {plots?.loss_curve && (
          <button onClick={() => setShowLoss(true)}>View Training Loss</button>
        )}

        {plots?.confusion_matrix && (
          <button onClick={() => setShowConfusion(true)}>
            View Confusion Matrix
          </button>
        )}

        {r.circuit_ascii && (
          <button onClick={() => setShowCircuit(true)}>
            View Circuit Diagram
          </button>
        )}
      </div>

      {/* Loss Modal */}
      <Modal
        visible={showLoss}
        title="Training Loss"
        onClose={() => setShowLoss(false)}
      >
        <img
          className="training_loss-confusion-img"
          src={`http://localhost:8000/${normalizePlotPath(plots.loss_curve)}?t=${Date.now()}`}
          alt="Loss Curve"
        />
      </Modal>

      {/* Confusion Modal */}
      <Modal
        visible={showConfusion}
        title="Confusion Matrix"
        onClose={() => setShowConfusion(false)}
      >
          <img
            className="training_loss-confusion-img"
            src={`http://localhost:8000/${normalizePlotPath(plots.confusion_matrix)}?t=${Date.now()}`}
            alt="Confusion Matrix"
          />
      </Modal>

      {/* Circuit Modal */}
      <Modal
        visible={showCircuit}
        title="Circuit Diagram (ASCII)"
        onClose={() => setShowCircuit(false)}
      >
        <pre
          className="ascii-circuit-pretty"
          dangerouslySetInnerHTML={{
            __html: decorateCircuit(r.circuit_ascii),
          }}
        ></pre>
      </Modal>

      {/* Performance Block */}
      {r.performance && (
        <div className="summary-card">
          <h3>Simulator Performance</h3>
          <div className="metrics-grid">
            <Metric label="Avg Memory (MB)" value={r.performance.avg_memory} />
            <Metric label="Max Memory (MB)" value={r.performance.max_memory} />
            <Metric label="Total Time (sec)" value={r.performance.total_time} />
            <Metric label="Total Gates" value={r.performance.total_gates} />
          </div>
        </div>
      )}

      {/* Circuit Summary */}
      {r.circuit_summary && (
        <div className="summary-card">
          <h3>Circuit Summary</h3>
          <div className="metrics-grid">
            <Metric label="Depth" value={r.circuit_summary.depth} />
            <Metric
              label="Num Gates"
              value={r.circuit_summary.num_gates}
            />
            <Metric
              label="Two-Qubit Gates"
              value={r.circuit_summary.two_qubit_gates}
            />
            <Metric
              label="Parameters"
              value={r.circuit_summary.num_parameters}
            />
            <Metric label="Qubits" value={r.circuit_summary.num_qubits} /> {/* NEW */}
          </div>
        </div>
      )}

      {/* 🔥 FINAL STATEVECTOR */}
      {r.state_summary && (
        <div className="summary-card">
          <h3>Final Statevector</h3>
          <pre className="state-preview">
            {JSON.stringify(r.state_summary, null, 2)}
          </pre>
        </div>
      )}

      {/* 🔥 Gate Timings */}
      {r.simulator_metrics && (
        <div className="summary-card">
          <h3>Gate Timings</h3>
          <ul className="gate-list">
            {Object.entries(r.simulator_metrics.gate_times || {}).map(
              ([gate, times]) => (
                <li key={gate}>
                  <strong>{gate}</strong>:{" "}
                  {times.map((t) => t.toFixed(6)).join(", ")}
                </li>
              )
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
// Normalize plot paths returned from backend (Windows may include backslashes
// or absolute paths). We return a relative URL segment pointing under /plots.
function normalizePlotPath(p) {
  if (!p) return p;
  try {
    // If path contains 'plots', trim everything before that so URL is /plots/.. 
    const idx = p.indexOf("plots");
    const sub = idx >= 0 ? p.slice(idx) : p;
    return sub.replace(/\\\\/g, "/").replace(/\\/g, "/").replace(/^\/+/, "");
  } catch (e) {
    return p.replace(/\\\\/g, "/").replace(/\\/g, "/");
  }
}

function Metric({ label, value }) {
  return (
    <div className="metric-card">
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value?.toFixed(4)}</div>
    </div>
  );
}
