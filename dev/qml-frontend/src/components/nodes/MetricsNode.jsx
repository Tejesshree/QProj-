import { Handle, Position } from "reactflow";

export default function MetricsNode({ data }) {
  return (
    <div
      className="rf-node"
      title={"Metrics: view training and evaluation metrics such as loss curve, confusion matrix, accuracy and other performance indicators."}
      style={{
        padding: "10px",
        borderRadius: "8px",
        background: "#2ba7b0",
        color: "white",
        fontSize: "14px",
        position: "relative",
        cursor: "grab",
        pointerEvents: "auto",
      }}
    >
      <Handle type="target" position={Position.Left} />
      Metrics
    </div>
  );
}
