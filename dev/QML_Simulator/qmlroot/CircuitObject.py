import json
import matplotlib.pyplot as plt
from transpiler.transpiler import QASM3Transpiler
from qiskit import QuantumCircuit
from qiskit import qpy
from datetime import datetime
from typing import Dict, Any, List, Optional

class CircuitObject:
    def __init__(self, name):
        self.name = name
        self.qubits = []
        self.classical_registers = []
        self.components = []
        self.connections = []

    def __repr__(self):
        return (f"CircuitObject(name={self.name},\n"
                f"  qubits={self.qubits},\n"
                f"  classical_registers={self.classical_registers},\n"
                f"  components={self.components},\n"
                f"  connections={self.connections})")

    def baseName(self):
        words = self.name.split()
        base_name = "_".join(words[:(len(words)-1)]).lower()

        return base_name
    
    def toQASM3(self):
        """Convert into OpenQASM 3.0 IR"""
        q3_transpiler = QASM3Transpiler(self)
        oq3 = q3_transpiler.transpile()

        return oq3
    
    def toQiskit(self):
        """Convert into Qiskit Quantum Circuit Object"""
        numQubits = len(self.qubits)
        numClbits = len(self.classical_registers)
        qc = QuantumCircuit(numQubits, numClbits)

        # Map Qubits to Indices
        qubitMap = {q["id"]: q["index"] for q in self.qubits}
        clbitMap = {r["id"]: r["index"] for r in self.classical_registers}

        for comp in self.components:
            t = comp["type"]

            if t == "Hadamard":
                qc.h(qubitMap[comp["qubit_targets"][0]])
            elif t == "Controlled-NOT":
                qc.cx(qubitMap[comp["control_qubit"][0]], qubitMap[comp["target_qubit"][0]])
            elif t == "Measurement":
                qc.measure(qubitMap[comp["qubit_targets"][0]], clbitMap[comp["classical_output_register"][0]])
            # to be extend for more gates 

        with open(f"qmlroot/qco/{self.baseName()}.qpy", "wb") as f:
            qpy.dump(qc, f)
        return qc
    
    def drawCustom(self, filename = None):
        qubits = self.qubits
        fig, ax = plt.subplots(figsize=(6, len(qubits)))
     
        # draw horizontal wires
        for i, q in enumerate(qubits):
            ax.hlines(y=i, xmin=0, xmax=10, color="black")
            ax.text(-0.5, i, q["id"], va="center")
     
        # place gates column by column
        col = 1
        for comp in self.components:
            targets = [q for q in comp["qubit_targets"]]
            for t in targets:
                idx = next(i for i, q in enumerate(qubits) if q["id"] == t)
                ax.add_patch(plt.Rectangle((col, idx-0.3), 0.6, 0.6, fill=True, color="lightblue"))
                ax.text(col+0.3, idx, comp["type"][0], ha="center", va="center")
            col += 1

        ax.axis("off")

        if filename:
            plt.savefig(filename, dpi=300, bbox_inches="tight")
            plt.close()
        else:
            plt.show()
    
    # =====================================================================
    # SERIALIZATION METHODS FOR JSON EXPORT/IMPORT
    # =====================================================================
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert CircuitObject to a JSON-serializable dictionary.
        Includes all circuit structure and components.
        """
        return {
            "name": str(self.name),
            "qubits": [dict(q) if isinstance(q, dict) else q.__dict__ for q in self.qubits],
            "classical_registers": [dict(r) if isinstance(r, dict) else r.__dict__ for r in self.classical_registers],
            "components": [dict(c) if isinstance(c, dict) else c.__dict__ for c in self.components],
            "connections": [dict(conn) if isinstance(conn, dict) else conn.__dict__ for conn in self.connections],
            "export_timestamp": datetime.utcnow().isoformat() + "Z",
            "version": "1.0",
        }
    
    def to_json(self) -> str:
        """
        Convert CircuitObject to JSON string.
        Uses JSON encoder that handles numpy types and other complex types.
        """
        import numpy as np
        
        def json_encoder(obj):
            """Custom JSON encoder for numpy and other types"""
            if isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            if isinstance(obj, datetime):
                return obj.isoformat()
            if isinstance(obj, dict):
                return {str(k): json_encoder(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [json_encoder(item) for item in obj]
            return str(obj)
        
        try:
            circuit_dict = self.to_dict()
            return json.dumps(circuit_dict, default=json_encoder, indent=2)
        except Exception as e:
            raise ValueError(f"Failed to serialize CircuitObject to JSON: {str(e)}")
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CircuitObject':
        """
        Reconstruct CircuitObject from dictionary.
        
        Args:
            data: Dictionary created by to_dict()
            
        Returns:
            CircuitObject instance
        """
        if not isinstance(data, dict):
            raise ValueError(f"Expected dict, got {type(data)}")
        
        name = data.get("name", "Imported_Circuit")
        circuit = cls(name)
        
        # Restore qubits
        circuit.qubits = data.get("qubits", [])
        
        # Restore classical registers
        circuit.classical_registers = data.get("classical_registers", [])
        
        # Restore components (gates, measurements, etc.)
        circuit.components = data.get("components", [])
        
        # Restore connections if present
        circuit.connections = data.get("connections", [])
        
        return circuit
    
    @classmethod
    def from_json(cls, json_str: str) -> 'CircuitObject':
        """
        Reconstruct CircuitObject from JSON string.
        
        Args:
            json_str: JSON string created by to_json()
            
        Returns:
            CircuitObject instance
        """
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON string: {str(e)}")
        except Exception as e:
            raise ValueError(f"Failed to deserialize CircuitObject from JSON: {str(e)}")