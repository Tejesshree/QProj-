# qmlroot/circ_obj/ghz_n_generator.py
from qmlroot.CircuitObject import CircuitObject

def _base_circuit(name: str, n: int):
    c = CircuitObject(name)
    for i in range(n):
        c.qubits.append({"id": f"q{i}", "index": i})
        c.classical_registers.append({"id": f"r{i}", "index": i})
    return c

def make_ghz(n: int, shots: int = 2000) -> CircuitObject:
    """
    GHZ(n): H on q0, then CX(qi -> qi+1) chain, measure all.
    """
    assert n >= 2, "GHZ requires n >= 2"
    c = _base_circuit(f"ghz_{n}", n)

    # H on first qubit
    c.components.append({
        "id": "H0",
        "type": "Hadamard",
        "qubit_targets": ["q0"],
        "parameters": {}
    })

    # CX chain q0->q1->...->q(n-1)
    for i in range(n - 1):
        c.components.append({
            "id": f"CX{i}_{i+1}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"],
            "control_qubit": [f"q{i}"],
            "target_qubit": [f"q{i+1}"],
            "parameters": {}
        })

    # One histogram measurement over all targets (shots)
    c.components.append({
        "id": "M_all",
        "type": "Measurement",
        "qubit_targets": [f"q{i}" for i in range(n)],
        "classical_output_register": [f"r{i}" for i in range(n)],
        "parameters": {"shots": shots}
    })
    return c
