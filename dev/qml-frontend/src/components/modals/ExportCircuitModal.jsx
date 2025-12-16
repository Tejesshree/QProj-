import React, { useState } from "react";
import "../styles/Modal.css";

export default function ExportCircuitModal({ 
  isOpen, 
  onClose, 
  jobId, 
  token, 
  onExportSuccess 
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [exportId, setExportId] = useState(null);
  const [exportedData, setExportedData] = useState(null);

  const handleExport = async () => {
    setLoading(true);
    setError(null);
    setExportId(null);

    try {
      // Call export endpoint
      const response = await fetch(`http://127.0.0.1:8000/api/circuit/${jobId}/export`, {
        method: "GET",
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json",
        }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Export failed");
      }

      const data = await response.json();
      setExportId(data.export_id);
      // Cache the returned export object (if present) to avoid extra downloads
      if (data.circuit_export) setExportedData(data.circuit_export);

      if (onExportSuccess) {
        onExportSuccess(data);
      }
    } catch (err) {
      setError(err.message);
      console.error("Export error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/circuit/${exportId}/download`, {
        method: "GET",
        headers: {
          "Authorization": `Bearer ${token}`,
        }
      });

      if (!response.ok) {
        throw new Error("Download failed");
      }

      // Create blob and download
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `circuit_${exportId}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      // Clear any previous error and close
      setError(null);
      onClose();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDownloadQASM = async () => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/circuit/${exportId}/download`, {
        method: "GET",
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json",
        }
      });

      if (!response.ok) {
        throw new Error("Download failed");
      }

      // Prefer cached export (returned by handleExport) if available
      let circuitObj = exportedData || null;
      let wrapper = null;
      if (!circuitObj) {
        wrapper = await response.json();

        // The backend returns a field `circuit_json` which is a JSON string.
        if (wrapper.circuit_json) {
          try {
            circuitObj = JSON.parse(wrapper.circuit_json);
          } catch (e) {
            circuitObj = wrapper.circuit_json;
          }
        } else if (wrapper.circuit_export) {
          circuitObj = wrapper.circuit_export;
        } else {
          circuitObj = wrapper;
        }
      }

      // Try multiple locations for QASM3 text
      const qasmCandidates = [
        circuitObj && circuitObj.circuit_qasm3,
        circuitObj && circuitObj.circuit_export && circuitObj.circuit_export.circuit_qasm3,
        circuitObj && circuitObj.execution_results && circuitObj.execution_results.circuit_qasm3,
        circuitObj && circuitObj.metadata && circuitObj.metadata.circuit_qasm3,
      ];

      const qasm = qasmCandidates.find((v) => typeof v === "string" && v.trim().length > 0);

      if (!qasm) {
        // Log the full export for debugging so developers can inspect why QASM is missing
        console.warn("QASM not found in circuit export. Export object:", circuitObj);
        if (wrapper) console.warn("Download wrapper:", wrapper);

        // Provide actionable error message to user
        throw new Error("No QASM3 representation found in export. You can try 'Regenerate QASM' to ask the server to build QASM for this export if possible.");
      }

      const blob = new Blob([qasm], { type: "text/plain;charset=utf-8" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `circuit_${exportId}.qasm`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      // Clear error state and close modal on success
      setError(null);
      onClose();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRegenerateQASM = async () => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/circuit/${exportId}/regenerate_qasm`, {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json",
        }
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || "Regeneration failed");
      }

      const data = await response.json();
      const qasm = data.circuit_qasm3;
      if (!qasm) throw new Error("Server returned no QASM3 text");

      // Update cache so future downloads find it
      setExportedData((prev) => ({ ...(prev || {}), circuit_qasm3: qasm }));

      // Trigger download
      const blob = new Blob([qasm], { type: "text/plain;charset=utf-8" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `circuit_${exportId}.qasm`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      // Clear any previous error and close
      setError(null);
      onClose();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Export Circuit</h2>
          <button 
            className="modal-close-btn" 
            onClick={onClose}
            style={{
              background: "none",
              border: "none",
              color: "#fff",
              fontSize: "24px",
              cursor: "pointer"
            }}
          >
            ✕
          </button>
        </div>

        <div className="modal-body" style={{ padding: "20px" }}>
          {error && (
            <div style={{
              background: "#8b2e2e",
              color: "#ff6b6b",
              padding: "12px",
              borderRadius: "6px",
              marginBottom: "16px",
              fontSize: "14px"
            }}>
              Error: {error}
            </div>
          )}

          {exportId ? (
            <div style={{
              background: "#1a3a1a",
              color: "#51cf66",
              padding: "16px",
              borderRadius: "6px",
              marginBottom: "16px"
            }}>
              <p style={{ margin: "0 0 8px 0" }}>✓ Circuit exported successfully!</p>
              <p style={{ margin: "0", fontSize: "12px" }}>
                Export ID: <code style={{ color: "#a9e34b" }}>{exportId}</code>
              </p>
            </div>
          ) : (
            <p style={{ color: "#aaa", marginBottom: "20px" }}>
              Export your circuit with all metadata for reproducibility and sharing.
            </p>
          )}

          <div style={{
            background: "#1a1a1a",
            padding: "12px",
            borderRadius: "6px",
            marginBottom: "20px",
            maxHeight: "300px",
            overflowY: "auto",
            fontSize: "12px",
            color: "#888"
          }}>
            <div style={{ marginBottom: "8px" }}>
              <strong>Export includes:</strong>
            </div>
            <ul style={{ margin: "0", paddingLeft: "20px" }}>
              <li>Complete circuit structure and gates</li>
              <li>Trained parameters and optimization history</li>
              <li>Reproducibility metadata (versions, seeds, configs)</li>
              <li>Execution results and performance metrics</li>
              <li>Circuit ASCII representation</li>
            </ul>
          </div>
        </div>

        <div className="modal-footer" style={{
          display: "flex",
          gap: "10px",
          justifyContent: "flex-end",
          padding: "16px 20px",
          borderTop: "1px solid rgba(255,255,255,0.1)"
        }}>
          <button
            onClick={onClose}
            style={{
              padding: "10px 16px",
              background: "#333",
              color: "#fff",
              border: "1px solid #555",
              borderRadius: "6px",
              cursor: "pointer",
              fontSize: "14px"
            }}
          >
            Close
          </button>

          {!exportId && (
            <button
              onClick={handleExport}
              disabled={loading}
              style={{
                padding: "10px 16px",
                background: "#3ccfff",
                color: "#000",
                border: "none",
                borderRadius: "6px",
                cursor: loading ? "not-allowed" : "pointer",
                fontWeight: "bold",
                opacity: loading ? 0.6 : 1
              }}
            >
              {loading ? "Exporting..." : "Export Circuit"}
            </button>
          )}

          {exportId && (
            <>
              <button
                onClick={handleDownload}
                style={{
                  padding: "10px 16px",
                  background: "#51cf66",
                  color: "#000",
                  border: "none",
                  borderRadius: "6px",
                  cursor: "pointer",
                  fontWeight: "bold"
                }}
              >
                Download JSON
              </button>

              <button
                onClick={handleDownloadQASM}
                style={{
                  padding: "10px 16px",
                  background: "#ffcc00",
                  color: "#000",
                  border: "none",
                  borderRadius: "6px",
                  cursor: "pointer",
                  fontWeight: "bold"
                }}
              >
                Download QASM
              </button>
              {(!exportedData || !exportedData.circuit_qasm3) && (
                <button
                  onClick={handleRegenerateQASM}
                  style={{
                    padding: "10px 16px",
                    background: "#ff8c42",
                    color: "#000",
                    border: "none",
                    borderRadius: "6px",
                    cursor: "pointer",
                    fontWeight: "bold"
                  }}
                >
                  Regenerate QASM
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
