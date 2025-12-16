from qmlroot.transpiler.gate_map import GATE_MAP

class QASM3Transpiler:
    def __init__(self, circuit):
        self.circuit = circuit

    def transpile(self):
        lines = ["OPENQASM 3.0;", 'include "stdgates.inc";']
        
        qubit_map = {q["id"]: q["index"] for q in self.circuit.qubits}
        clbit_map = {r["id"]: r["index"] for r in self.circuit.classical_registers}

        lines.append(f"qubit[{len(qubit_map)}] q;")
        if len(clbit_map) > 0:
            lines.append(f"bit[{len(clbit_map)}] c;")

        for op in self.circuit.components:
            g = GATE_MAP.get(op["type"], op["type"])

            if g == "measure":
                qid = op["qubit_targets"][0]
                cid = op["classical_output_register"][0]
                q_idx = qubit_map[qid]
                c_idx = clbit_map[cid]

                lines.append(f"c[{c_idx}] = measure q[{q_idx}];")
            else:
                qs = [f"q[{qubit_map[qid]}]" for qid in op["qubit_targets"]]
                
                if "parameters" in op and op["parameters"]:
                    params = op["parameters"]

                    if op["type"] in ["RX", "RY", "RZ", "U1"]:
                        param_values = [params.get("theta", params.get("lambda", 0.0))]
                    elif op["type"] == "U2":
                        param_values = [params.get("phi", 0.0), params.get("lambda", 0.0)]
                    elif op["type"] == "U3":
                        param_values = [
                            params.get("theta", 0.0),
                            params.get("phi", 0.0), 
                            params.get("lambda", 0.0)
                        ]
                    else:
                        param_values = list(params.values()) if params else []
                else:
                    lines.append(f"{g} " + ", ".join(qs) + ";")

        return "\n".join(lines)
