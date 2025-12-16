# qmlsim/interop/cd_import.py
from __future__ import annotations
from typing import Any, Dict, List
from ..api.circuit import Op, CircuitObj
from ..core.gates_min import get_gate

def _map_type(t: str) -> str:
    t = t.strip().lower()
    if t in ("h", "hadamard"):
        return "H"
    if t in ("cx", "cnot", "controlled-not"):
        return "CNOT"
    if t in ("m", "measure", "measurement"):
        return "MEASURE"
    raise ValueError(f"Unsupported component type: {t}")

def from_cd_dict(d: Dict[str, Any]) -> CircuitObj:
    n_qubits = len(d.get("qubits", []))
    qmap = {q["id"]: int(q["index"]) for q in d.get("qubits", [])}

    ops: List[Op] = []
    measure_any = False

    for comp in d.get("components", []):
        typ = comp["type"].strip()

        # measurement is non-unitary; coalesce to one MEASURE-all
        if typ.lower() in ("m", "measure", "measurement"):
            measure_any = True
            continue

        gate = get_gate(typ)  # aliases like "Hadamard", "Pauli-X", "Controlled-NOT"

        if gate.name in ("H","X"):
            targets = [qmap[comp["qubit_targets"][0]]]
            ops.append(Op(name=gate.name, targets=targets))
        elif gate.name == "CNOT":
            c = qmap[comp["control_qubit"]]
            t = qmap[comp["target_qubit"]]
            ops.append(Op(name=gate.name, targets=[t], controls=[c]))
        else:
            raise ValueError(f"Unsupported component: {typ}")

    if measure_any:
        ops.append(Op(name="MEASURE", targets=list(range(n_qubits))))

    return CircuitObj(n_qubits=n_qubits, ops=ops)
