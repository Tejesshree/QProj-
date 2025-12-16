import React, { useState, useRef } from "react";
import "../styles/Modal.css";

export default function ImportCircuitModal({ 
  isOpen, 
  onClose, 
  token, 
  onImportSuccess 
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [importData, setImportData] = useState(null);
  const fileInputRef = useRef(null);

  // Reset modal state when opened to allow importing a different file
  React.useEffect(() => {
    if (isOpen) {
      setLoading(false);
      setError(null);
      setImportData(null);
      try {
        if (fileInputRef.current) fileInputRef.current.value = null;
      } catch (e) {
        // ignore
      }
    }
  }, [isOpen]);

  const handleFileSelect = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setLoading(true);
    setError(null);
    setImportData(null);

    try {
      // Read file contents client-side and do basic validation before upload
      const text = await file.text();
      let parsed = null;
      try {
        parsed = JSON.parse(text);
      } catch (e) {
        throw new Error("Selected file is not valid JSON");
      }

      // Support wrapped exports (with 'circuit_export') and download-wrapper (with 'circuit_json')
      let payloadCandidate = parsed;
      if (parsed && parsed.circuit_export) {
        payloadCandidate = parsed.circuit_export;
      } else if (parsed && parsed.circuit_json) {
        // The download endpoint returns { status, circuit_json: "{...}", filename }
        // Parse the inner JSON string if present
        try {
          const inner = JSON.parse(parsed.circuit_json);
          payloadCandidate = inner;
        } catch (e) {
          throw new Error("Invalid circuit export: inner 'circuit_json' is not valid JSON");
        }
      }

      // If metadata isn't directly present, try to find it anywhere in the object
      const findMetadataContainer = (obj, maxDepth = 6) => {
        const seen = new Set();
        function helper(o, depth) {
          if (!o || typeof o !== 'object' || depth <= 0) return null;
          if (seen.has(o)) return null;
          seen.add(o);

          if (o.metadata || o.circuit_metadata) return o;

          for (const key of Object.keys(o)) {
            const val = o[key];
            // If the value is an object, search inside it
            if (val && typeof val === 'object') {
              const found = helper(val, depth - 1);
              if (found) return found;
            }
            // If the value is a JSON string, try to parse and search inside
            if (typeof val === 'string') {
              try {
                const parsedInner = JSON.parse(val);
                const found = helper(parsedInner, depth - 1);
                if (found) return found;
              } catch (e) {
                // not JSON, ignore
              }
            }
          }
          return null;
        }
        return helper(obj, maxDepth);
      };

      const container = findMetadataContainer(payloadCandidate);
      if (container) {
        payloadCandidate = container;
      }

      // Accept either 'metadata' (current format) or 'circuit_metadata' (legacy/storage key)
      if (!payloadCandidate.metadata && !payloadCandidate.circuit_metadata) {
        throw new Error("Invalid circuit export: missing 'metadata' field. Ensure you selected a valid circuit export JSON.");
      }

      // If validation passed, upload the original file to the backend
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch("http://127.0.0.1:8000/api/circuit/import", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${token}`,
        },
        body: formData
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Import failed");
      }

      const data = await response.json();
      setImportData(data);

      if (onImportSuccess) {
        onImportSuccess(data);
      }
    } catch (err) {
      setError(err.message);
      console.error("Import error:", err);
    } finally {
      setLoading(false);
      // Clear the file input so selecting the same file again will fire onChange
      try {
        if (fileInputRef.current) fileInputRef.current.value = null;
      } catch (e) {
        // ignore
      }
    }
  };

  const handleLoadIntoBuilder = () => {
    if (importData && onImportSuccess) {
      // Pass data to parent to load into pipeline builder
      onImportSuccess(importData, true);
      onClose();
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Import Circuit</h2>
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

          {importData ? (
            <div style={{ marginBottom: "20px" }}>
              <div style={{
                background: "#1a3a1a",
                color: "#51cf66",
                padding: "16px",
                borderRadius: "6px",
                marginBottom: "16px"
              }}>
                <p style={{ margin: "0 0 8px 0" }}>✓ Circuit imported successfully!</p>
                <p style={{ margin: "0", fontSize: "12px" }}>
                  Import ID: <code style={{ color: "#a9e34b" }}>{importData.import_id}</code>
                </p>
              </div>

              <div style={{
                background: "#1a1a1a",
                padding: "12px",
                borderRadius: "6px",
                fontSize: "12px"
              }}>
                <div style={{ marginBottom: "12px" }}>
                  <strong style={{ color: "#67e8f9" }}>Imported Configuration:</strong>
                </div>
                {importData.circuit_config && (
                  <div style={{ marginBottom: "8px" }}>
                    <div><strong>Circuit:</strong> {importData.circuit_config.name}</div>
                    <div><strong>Qubits:</strong> {importData.circuit_config.n_qubits || "—"}</div>
                  </div>
                )}
                {importData.model_config && (
                  <div style={{ marginBottom: "8px" }}>
                    <div><strong>Feature Map:</strong> {importData.model_config.fm_type || "—"}</div>
                    <div><strong>Ansatz:</strong> {importData.model_config.ansatz_type || "—"}</div>
                  </div>
                )}
                {importData.training_config && (
                  <div>
                    <div><strong>Optimizer:</strong> {importData.training_config.optimizer || "—"}</div>
                    <div><strong>Learning Rate:</strong> {importData.training_config.lr || "—"}</div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div style={{
              border: "2px dashed #3ccfff",
              borderRadius: "6px",
              padding: "24px",
              textAlign: "center",
              cursor: "pointer",
              transition: "all 0.2s"
            }}>
              <div style={{ fontSize: "32px", marginBottom: "12px" }}>📄</div>
              <p style={{ margin: "0 0 8px 0", fontWeight: "bold" }}>
                Click to select circuit JSON file
              </p>
              <p style={{ margin: "0", fontSize: "12px", color: "#888" }}>
                or drag and drop
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".json"
                onChange={handleFileSelect}
                style={{ display: "none" }}
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                style={{
                  marginTop: "12px",
                  padding: "8px 16px",
                  background: "#3ccfff",
                  color: "#000",
                  border: "none",
                  borderRadius: "4px",
                  cursor: "pointer",
                  fontWeight: "bold",
                  fontSize: "12px"
                }}
              >
                {loading ? "Importing..." : "Select File"}
              </button>
            </div>
          )}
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

          {importData && (
            <button
              onClick={handleLoadIntoBuilder}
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
              Load into Builder
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
