import { Handle, Position } from "reactflow";

export default function OptimizerNode({ data }) {
  return (
    <div
      className="rf-node"
      title={"Optimizer: choose the optimization algorithm (Adam, RMSProp, SPSA, etc.) and learning hyperparameters."}
      style={{
        padding: "10px",
        borderRadius: "8px",
        background: "#2bb06b",
        color: "white",
        fontSize: "14px",
        position: "relative",
        cursor: "grab",
        pointerEvents: "auto",
      }}
    >
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      Optimizer
    </div>
  );
}
