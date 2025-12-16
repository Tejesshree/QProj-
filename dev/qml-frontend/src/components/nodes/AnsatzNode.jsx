import { Handle, Position } from "reactflow";

export default function AnsatzNode({ data }) {
  return (
    <div
      className="rf-node"
      title={"Ansatz: parameterized quantum circuit that defines the model. Configure layers and entanglement."}
      style={{
        padding: "10px",
        borderRadius: "8px",
        background: "#b0742b",
        color: "white",
        fontSize: "14px",
        position: "relative",
        cursor: "grab",
        pointerEvents: "auto",
      }}
    >
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      Ansatz
    </div>
  );
}
