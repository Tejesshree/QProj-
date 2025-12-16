import matplotlib.pyplot as plt
from qmlroot.transpiler.transpiler import QASM3Transpiler
from qiskit import QuantumCircuit
from qiskit import qpy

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