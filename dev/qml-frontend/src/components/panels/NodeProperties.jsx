import React from "react";
import "../../styles/nodeProperties.css";

export default function NodeProperties({ node, updateNode }) {
  const [csvPreview, setCsvPreview] = React.useState(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState(null);
  const fileInputRef = React.useRef(null);

  if (!node) return <p>No node selected</p>;

  const { id, type, data } = node;
  const config = data?.config || {};

  const handleChange = (e) => {
    const { name, value } = e.target;
    let val;
    if (name === 'n_qubits' && value === '') {
      val = null;
    } else {
      val = isNaN(Number(value)) ? value : Number(value);
    }
    updateNode(id, { [name]: val });
  };

  // Open system file explorer
  const openFileDialog = () => {
    fileInputRef.current?.click();
  };

  // Handle file selection from system explorer
  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Get the full file path (Note: browsers restrict access, but we can get name)
    // We'll send the file itself to backend via FormData
    await uploadAndPreviewCSV(file);
  };

  // Upload CSV and get preview
  const uploadAndPreviewCSV = async (file) => {
    if (!file) {
      setError("Please select a CSV file");
      return;
    }

    setLoading(true);
    setError(null);
    setCsvPreview(null);

    try {
      // Create FormData and send file to backend
      const formData = new FormData();
      formData.append("file", file);
      formData.append("top_k", "5");

      const response = await fetch("http://127.0.0.1:8000/api/preview-csv-upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `Failed to fetch CSV: ${response.statusText}`);
      }

      const data = await response.json();
      console.log("[DEBUG] CSV preview received:", data);
      
      setCsvPreview(data.data);
      // Store the temp_path returned from backend and filename
      updateNode(id, {
        csv_file: file,
        csv_filename: file.name,
        csv_path: data.data.temp_path || file.name,  // Use temp_path from backend
      });
    } catch (err) {
      console.error("Error uploading CSV:", err.message);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Handle column selection (multi-select)
  const handleColumnSelect = (e) => {
    const selected = Array.from(e.target.selectedOptions, option => option.value);
    updateNode(id, { feature_columns: selected });
  };

  // Handle label column selection
  const handleLabelSelect = (e) => {
    updateNode(id, { label_column: e.target.value });
  };

  // Handle preprocessing selection
  const handlePreprocessing = (e) => {
    const method = e.target.value;
    updateNode(id, {
      preprocessing: method ? { method, test_split: 0.2 } : null,
    });
  };

  function renderFields() {
    switch (type) {
      case "datasetNode":
        return (
          <>
            <div className="props-group-title">Dataset Settings</div>

            <div className="props-field">
              <label>Dataset Source</label>
              <select
                name="dataset"
                value={config.dataset || ""}
                onChange={handleChange}
              >
                <option value="">Select dataset</option>
                <option value="xor">XOR dataset</option>
                <option value="iris">Iris</option>
                <option value="unsw_v2">UNSW V2</option>
                <option value="csv">Custom CSV</option>
              </select>
            </div>

            {/* CSV-specific UI */}
            {config.dataset === "csv" && (
              <>
                <div className="props-field">
                  <label>Select CSV File</label>
                  
                  {/* Hidden file input - opens system file explorer */}
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv"
                    onChange={handleFileSelect}
                    style={{ display: "none" }}
                  />
                  
                  {/* Browse button */}
                  <button
                    onClick={openFileDialog}
                    disabled={loading}
                    style={{
                      width: "100%",
                      padding: "12px",
                      cursor: loading ? "wait" : "pointer",
                      background: "#28a745",
                      color: "white",
                      border: "none",
                      borderRadius: "4px",
                      fontSize: "14px",
                      fontWeight: "bold",
                      transition: "background 0.2s",
                    }}
                    onMouseEnter={(e) => !loading && (e.target.style.background = "#218838")}
                    onMouseLeave={(e) => !loading && (e.target.style.background = "#28a745")}
                  >
                    {loading ? "📂 Loading..." : (config.csv_filename ? `📂 ${config.csv_filename}` : "📂 Browse CSV File")}
                  </button>

                  {/* Display selected file */}
                  {config.csv_filename && (
                    <p style={{
                      fontSize: "11px",
                      color: "#aaa",
                      marginTop: "8px",
                      wordBreak: "break-all",
                      padding: "8px",
                      background: "#333",
                      borderRadius: "4px",
                      border: "1px solid #555",
                    }}>
                      <strong>File:</strong> {config.csv_filename}
                    </p>
                  )}
                </div>

                {error && (
                  <div
                    style={{
                      color: "#ff6b6b",
                      fontSize: "12px",
                      marginTop: "8px",
                      padding: "8px",
                      background: "#ffe0e0",
                      borderRadius: "4px",
                    }}
                  >
                    {error}
                  </div>
                )}

                {/* CSV Preview Table */}
                {csvPreview && (
                  <>
                    <div className="props-field" style={{ marginTop: "16px" }}>
                      <p style={{ fontSize: "12px", color: "#999" }}>
                        File: {csvPreview.file_path}
                      </p>
                      <p style={{ fontSize: "12px", color: "#999" }}>
                        Shape: {csvPreview.shape.rows} rows × {csvPreview.shape.cols} cols
                      </p>

                      {/* Preview table */}
                      <div style={{ marginTop: "8px", maxHeight: "200px", overflowY: "auto" }}>
                        <table
                          style={{
                            width: "100%",
                            fontSize: "11px",
                            borderCollapse: "collapse",
                            border: "1px solid #555",
                          }}
                        >
                          <thead>
                            <tr style={{ background: "#444", color: "#fff" }}>
                              {csvPreview.columns.map((col) => (
                                <th
                                  key={col}
                                  style={{
                                    padding: "4px 8px",
                                    textAlign: "left",
                                    borderRight: "1px solid #555",
                                  }}
                                >
                                  {col}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {csvPreview.rows.map((row, idx) => (
                              <tr key={idx} style={{ background: idx % 2 ? "#333" : "#2a2a2a" }}>
                                {csvPreview.columns.map((col) => (
                                  <td
                                    key={col}
                                    style={{
                                      padding: "4px 8px",
                                      borderRight: "1px solid #444",
                                    }}
                                  >
                                    {row[col]}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Feature column selector */}
                    <div className="props-field" style={{ marginTop: "16px" }}>
                      <label>Select Feature Columns (Ctrl+Click for multiple)</label>
                      <select
                        multiple
                        value={config.feature_columns || []}
                        onChange={handleColumnSelect}
                        style={{
                          width: "100%",
                          minHeight: "100px",
                          padding: "8px",
                          background: "#333",
                          color: "#fff",
                          border: "1px solid #555",
                          borderRadius: "4px",
                        }}
                      >
                        {csvPreview.columns.map((col) => (
                          <option key={col} value={col}>
                            {col}
                          </option>
                        ))}
                      </select>
                      <p style={{ fontSize: "11px", color: "#999", marginTop: "4px" }}>
                        Selected: {config.feature_columns?.length || 0} columns
                      </p>
                    </div>

                    {/* Label column selector */}
                    <div className="props-field">
                      <label>Label Column</label>
                      <select
                        value={config.label_column || ""}
                        onChange={handleLabelSelect}
                        style={{
                          width: "100%",
                          padding: "8px",
                          background: "#333",
                          color: "#fff",
                          border: "1px solid #555",
                          borderRadius: "4px",
                        }}
                      >
                        <option value="">Select label column</option>
                        {csvPreview.columns.map((col) => (
                          <option key={col} value={col}>
                            {col}
                          </option>
                        ))}
                      </select>
                    </div>

                    {/* Preprocessing */}
                    <div className="props-field">
                      <label>Preprocessing</label>
                      <select
                        value={config.preprocessing?.method || ""}
                        onChange={handlePreprocessing}
                        style={{
                          width: "100%",
                          padding: "8px",
                          background: "#333",
                          color: "#fff",
                          border: "1px solid #555",
                          borderRadius: "4px",
                        }}
                      >
                        <option value="">None</option>
                        <option value="minmax">Min-Max Scaler (0-1)</option>
                        <option value="standard">Standard Scaler (μ=0, σ=1)</option>
                        <option value="robust">Robust Scaler (IQR-based)</option>
                        <option value="pca">PCA (Dimensionality Reduction)</option>
                      </select>
                    </div>

                    {/* PCA Components Slider */}
                    {config.preprocessing?.method === "pca" && (
                      <div className="props-field">
                        <label>PCA Components: {config.preprocessing?.pca_components || 5}</label>
                        <input
                          type="range"
                          min="1"
                          max={Math.min(10, csvPreview?.shape?.cols || 10)}
                          value={config.preprocessing?.pca_components || 5}
                          onChange={(e) => {
                            updateNode(id, {
                              preprocessing: {
                                ...config.preprocessing,
                                pca_components: parseInt(e.target.value),
                              },
                            });
                          }}
                          style={{
                            width: "100%",
                            cursor: "pointer",
                          }}
                        />
                      </div>
                    )}
                  </>
                )}
              </>
            )}
          </>
        );

      case "featureMapNode":
        return (
          <>
            <div className="props-group-title">Feature Map Settings</div>

            <div className="props-field">
              <label>Feature Map</label>
              <select
                name="fm_type"
                value={config.fm_type || ""}
                onChange={handleChange}
              >
                <option value="">Select FM</option>
                <option value="ZZ">ZZ Feature Map</option>
                <option value="RY">RY Feature Map</option>
                <option value="Angle">Angle Encoding</option>
                <option value="Z">Z Feature Map</option>
                <option value="Pauli">Pauli Feature Map</option>
              </select>
            </div>

            <div className="props-field">
              <label>Scale</label>
              <input
                type="number"
                step="0.1"
                name="scale"
                value={config.scale ?? 1.0}
                onChange={handleChange}
              />
            </div>

            <div className="props-field">
              <label>Entanglement</label>
              <select
                name="entanglement"
                value={config.entanglement || "linear"}
                onChange={handleChange}
              >
                <option value="linear">Linear</option>
                <option value="circular">Circular</option>
                <option value="pairwise">Pair-wise</option> 
                <option value="full">Full</option>
                <option value="none">None</option>
              </select>
            </div>

            {config.fm_type === 'Angle' && (
              <>
                <div className="props-field">
                  <label>Rotation Axis</label>
                  <select
                    name="rotation"
                    value={config.rotation || 'ry'}
                    onChange={handleChange}
                  >
                    <option value="ry">RY</option>
                    <option value="rx">RX</option>
                    <option value="rz">RZ</option>
                  </select>
                </div>

                <div className="props-field">
                  <label>Number of Qubits (optional)</label>
                  <input
                    type="number"
                    name="n_qubits"
                    min="1"
                    value={config.n_qubits ?? ''}
                    onChange={handleChange}
                    placeholder="Auto (uses feature length)"
                  />
                </div>
              </>
            )}
          </>
        );

      case "ansatzNode":
        return (
          <>
            <div className="props-group-title">Ansatz Settings</div>

            <div className="props-field">
              <label>Ansatz Type</label>
              <select
                name="ansatz_type"
                value={config.ansatz_type || ""}
                onChange={handleChange}
              >
                <option value="">Select ansatz</option>
                <option value="real_amplitude">Real Amplitude</option>
                <option value="hardware_efficient">Hardware Efficient</option>
                <option value="twolocal">TwoLocal</option>
              </select>
            </div>

            <div className="props-field">
              <label>Layers</label>
              <input
                type="number"
                name="layers"
                value={config.layers ?? 2}
                onChange={handleChange}
              />
            </div>

            {config.ansatz_type === 'twolocal' && (
              <>
                <div className="props-field">
                  <label>Rotation Gates</label>
                  <select
                    name="rotation_gates"
                    value={config.rotation_gates || 'RY'}
                    onChange={handleChange}
                  >
                    <option value="RY">RY</option>
                    <option value="RX">RX</option>
                    <option value="RZ">RZ</option>
                    <option value="RY,RZ">RY + RZ</option>
                    <option value="RX,RZ">RX + RZ</option>
                    <option value="RX,RY,RZ">RX + RY + RZ</option>
                  </select>
                </div>

                <div className="props-field">
                  <label>Entanglement Gate</label>
                  <select
                    name="entanglement_gate"
                    value={config.entanglement_gate || 'CX'}
                    onChange={handleChange}
                  >
                    <option value="CX">CNOT (CX)</option>
                    <option value="CZ">CZ</option>
                    <option value="CRX">Controlled-RX</option>
                  </select>
                </div>

                <div className="props-field">
                  <label>Entanglement Pattern</label>
                  <select
                    name="entanglement_pattern"
                    value={config.entanglement_pattern || 'linear'}
                    onChange={handleChange}
                  >
                    <option value="linear">Linear</option>
                    <option value="circular">Circular</option>
                    <option value="pairwise">Pair-wise</option>
                    <option value="full">Full (All-to-All)</option>
                    <option value="none">None</option>
                  </select>
                </div>
              </>
            )}
          </>
        );

      case "optimizerNode":
        return (
          <>
            <div className="props-group-title">Optimizer Settings</div>

            <div className="props-field">
              <label>Optimizer</label>
              <select
                name="optimizer"
                value={config.optimizer || ""}
                onChange={handleChange}
              >
                <option value="spsa">SPSA (Simultaneous Perturbation)</option>
                <option value="finite_diff">Finite Difference</option>
                <option value="adam">Adam</option>
                <option value="rmsprop">RMSProp</option>
              </select>
            </div>

            <div className="props-field">
              <label>Max Iters</label>
              <input
                type="number"
                name="max_iters"
                value={config.max_iters ?? 20}
                onChange={handleChange}
              />
            </div>

            <div className="props-field">
              <label>Learning Rate</label>
              <input
                type="number"
                step="0.001"
                name="lr"
                value={config.lr ?? 0.01}
                onChange={handleChange}
              />
            </div>

            {(config.optimizer === "spsa" || config.optimizer === "finite_diff") && (
              <div className="props-field">
                <label>Epsilon (Perturbation/Step)</label>
                <input
                  type="number"
                  step="0.01"
                  name="epsilon"
                  value={config.epsilon ?? 0.05}
                  onChange={handleChange}
                />
              </div>
            )}

            {config.optimizer === "adam" && (
              <>
                <div className="props-field">
                  <label>Beta1 (1st moment decay)</label>
                  <input
                    type="number"
                    step="0.01"
                    name="beta1"
                    value={config.beta1 ?? 0.9}
                    min="0"
                    max="0.999"
                    onChange={handleChange}
                  />
                </div>
                <div className="props-field">
                  <label>Beta2 (2nd moment decay)</label>
                  <input
                    type="number"
                    step="0.001"
                    name="beta2"
                    value={config.beta2 ?? 0.999}
                    min="0"
                    max="0.9999"
                    onChange={handleChange}
                  />
                </div>
                <div className="props-field">
                  <label>Epsilon</label>
                  <input
                    type="number"
                    step="0.0001"
                    name="epsilon"
                    value={config.epsilon ?? 1e-8}
                    onChange={handleChange}
                  />
                </div>
              </>
            )}

            {config.optimizer === "rmsprop" && (
              <>
                <div className="props-field">
                  <label>Beta (decay rate)</label>
                  <input
                    type="number"
                    step="0.01"
                    name="beta"
                    value={config.beta ?? 0.9}
                    min="0"
                    max="0.999"
                    onChange={handleChange}
                  />
                </div>
                <div className="props-field">
                  <label>Epsilon</label>
                  <input
                    type="number"
                    step="0.0001"
                    name="epsilon"
                    value={config.epsilon ?? 1e-8}
                    onChange={handleChange}
                  />
                </div>
              </>
            )}
          </>
        );

      case "metricsNode":
        return (
          <>
            <div className="props-group-title">Metrics Node</div>
            <p style={{ color: "#ccc" }}>No configurable properties.</p>
          </>
        );

      default:
        return <p>No config available</p>;
    }
  }

  return (
    <div className="node-properties">
      <h3>{type} Properties</h3>
      <div className="props-container">{renderFields()}</div>
    </div>
  );
}
