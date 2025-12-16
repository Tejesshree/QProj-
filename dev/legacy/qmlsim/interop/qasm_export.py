# qmlsim/interop/qasm_export.py
from ..api.circuit import CircuitObj
from ..core.gates_min import get_gate

def to_qasm3(circ: CircuitObj, include_measure_bits: bool = True) -> str:
    lines = ["OPENQASM 3;", 'include "stdgates.inc";']
    lines.append(f"qubit[{circ.n_qubits}] q;")

    has_measure = any(op.name.upper() == "MEASURE" for op in circ.ops)
    if include_measure_bits and has_measure:
        lines.append(f"bit[{circ.n_qubits}] c;")
    lines.append("")

    for op in circ.ops:
        if op.name.upper() == "MEASURE":
            if include_measure_bits:
                lines.append("measure q -> c;")
            else:
                for i in op.targets:
                    lines.append(f"measure q[{i}] -> c[{i}];")
            continue

        gate = get_gate(op.name)
        lines.extend(gate.emit(op.targets, op.controls))

    return "\n".join(lines) + "\n"
