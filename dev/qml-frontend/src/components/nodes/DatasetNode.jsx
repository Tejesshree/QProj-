import { Handle, Position } from "reactflow";

export default function DatasetNode({ data }) {
  const config = data?.config || {};
  
  // Determine if custom CSV or built-in dataset
  const hasCSV = config.csv_path && config.csv_path.length > 0;
  const dataset = config.dataset || "";
  
  // Dataset feature counts (approximate for built-in datasets)
  const datasetInfo = {
    xor: { name: "XOR", features: 2, description: "XOR Classification" },
    iris: { name: "Iris", features: 4, description: "Iris Binary Classification" },
    unsw_v2: { name: "UNSW V2", features: 5, description: "Network Security" },
  };
  
  // Get info for current dataset
  const info = datasetInfo[dataset] || null;
  
  // Determine background color
  let bgColor = "#2b6cb0"; // default gray-blue
  if (hasCSV) {
    bgColor = "#2b6cb0"; // green for CSV
  } else if (info) {
    bgColor = "#2b6cb0"; // darker blue for built-in datasets
  }
  
  return (
    <div
      className="rf-node"
      title={hasCSV ? `Dataset: custom CSV (${config.csv_path.split(/[\\\/]/).pop()}) — features: ${config.feature_columns ? config.feature_columns.length : 'unknown'}` : info ? `${info.name}: ${info.description} — features: ${info.features}` : 'Select a dataset to provide input data for the pipeline'}
      style={{
        padding: "12px",
        borderRadius: "8px",
        background: bgColor,
        color: "white",
        fontSize: "14px",
        position: "relative",
        cursor: "grab",
        pointerEvents: "auto",
        border: "2px solid rgba(255, 255, 255, 0.2)",
      }}
    >
      <Handle type="source" position={Position.Right} />
      <div>
        <strong> Dataset</strong>
        
        {/* Show selected dataset info */}
        {hasCSV && (
          <>
            <div style={{ fontSize: "12px", marginTop: "6px", fontWeight: "bold", color: "#90ee90" }}>
              ✅ CSV: {config.csv_path.split(/[\\\/]/).pop()}
            </div>
            {config.feature_columns && (
              <div style={{ fontSize: "11px", marginTop: "4px", opacity: 0.9 }}>
                Features: {config.feature_columns.length}
              </div>
            )}
          </>
        )}
        
        {info && (
          <>
            <div style={{ fontSize: "12px", marginTop: "6px", fontWeight: "bold", color: "#90ee90" }}>
               {info.name}
            </div>
            <div style={{ fontSize: "11px", marginTop: "2px", opacity: 0.85 }}>
              {info.description}
            </div>
            <div style={{ fontSize: "11px", marginTop: "4px", opacity: 0.8 }}>
              Features: {info.features}
            </div>
          </>
        )}
        
        {!hasCSV && !info && (
          <div style={{ fontSize: "12px", marginTop: "6px", opacity: 0.7 }}>
            ⚠ Select a dataset
          </div>
        )}
      </div>
    </div>
  );
}
