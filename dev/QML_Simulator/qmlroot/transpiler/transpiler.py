from transpiler.gate_map import GATE_MAP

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
                # Use OpenQASM 3 measurement routing syntax: `measure q[i] -> c[i];`
                qid = op["qubit_targets"][0]
                cid = op["classical_output_register"][0]
                q_idx = qubit_map[qid]
                c_idx = clbit_map[cid]

                lines.append(f"measure q[{q_idx}] -> c[{c_idx}];")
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
                    # Emit gate with parameter list, e.g. `rx(theta) q[0];` or `u3(t,p,l) q[0];`
                    try:
                        param_str = ", ".join(str(float(v)) for v in param_values)
                    except Exception:
                        # Fallback to plain string join if values are not numeric
                        param_str = ", ".join(str(v) for v in param_values)

                    lines.append(f"{g}({param_str}) " + ", ".join(qs) + ";")
                else:
                    lines.append(f"{g} " + ", ".join(qs) + ";")

        return "\n".join(lines)
