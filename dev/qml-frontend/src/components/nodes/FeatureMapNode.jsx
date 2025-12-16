import { Handle, Position } from "reactflow";

export default function FeatureMapNode({ data }) {
  return (
    <div
      className="rf-node"
      title={"Feature Map: encodes input features into quantum states. Choose a feature map type (RY/Z/ZZ/Pauli) and set entanglement/layers."}
      style={{
        padding: "10px",
        borderRadius: "8px",
        background: "#6b2bb0",
        color: "white",
        fontSize: "14px",
        position: "relative",
        cursor: "grab",
        pointerEvents: "auto",
      }}
    >
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      Feature Map
    </div>
  );
}
