# qmlroot/circ_obj/w_state_n_generator.py
import math
from qmlroot.CircuitObject import CircuitObject

def _base_circuit(name: str, n: int):
    c = CircuitObject(name)
    for i in range(n):
        c.qubits.append({"id": f"q{i}", "index": i})
        c.classical_registers.append({"id": f"r{i}", "index": i})
    return c

def make_w(n: int, shots: int = 2000) -> CircuitObject:
    """
    W(n) using a CRY + CX ladder (n-1 stages).
    Start in |10..0> by applying X to q0, then distribute amplitude.
    Gate counts (n qubits): 1 X + (n-1) CRY + (n-1) CX + 1 Measurement.
    """
    assert n >= 2, "W state requires n >= 2"
    c = _base_circuit(f"w_{n}", n)

    # Prepare |1 0 ... 0>  (flip q0)
    c.components.append({
        "id": "X0",
        "type": "Pauli-X",
        "qubit_targets": ["q0"],
        "parameters": {}
    })

    # Ladder of CRY then CX
    for k in range(n - 1):
        theta = 2.0 * math.acos(math.sqrt((n - k - 1) / (n - k)))
        # Controlled-RY(control= qk, target= q(k+1), angle theta)
        c.components.append({
            "id": f"CRY_{k}_{k+1}",
            "type": "Controlled-RY",
            "qubit_targets": [f"q{k}", f"q{k+1}"],
            "control_qubit": [f"q{k}"],
            "target_qubit": [f"q{k+1}"],
            "parameters": {"theta": theta}
        })
        # CX(target -> control) to "move" the 1
        c.components.append({
            "id": f"CX_{k+1}_{k}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{k+1}", f"q{k}"],
            "control_qubit": [f"q{k+1}"],
            "target_qubit": [f"q{k}"],
            "parameters": {}
        })

    # Measure all
    c.components.append({
        "id": "M_all",
        "type": "Measurement",
        "qubit_targets": [f"q{i}" for i in range(n)],
        "classical_output_register": [f"r{i}" for i in range(n)],
        "parameters": {"shots": shots}
    })
    return c
