# qmlroot/qml/qmlcir/ansatz_builders.py
import numpy as np
from qmlroot.CircuitObject import CircuitObject

def _base_circuit(n_qubits, name="ansatz"):
    c = CircuitObject(name)
    c.qubits = [{"id": f"q{i}", "index": i} for i in range(n_qubits)]
    c.classical_registers = [{"id": f"c{i}", "index": i} for i in range(n_qubits)]
    c.components = []
    return c

def _get_or_init_params_hwe(n_qubits, n_layers, params):
    # HEA: each (layer, qubit) has RY and RZ
    if params is not None:
        return params
    np.random.seed(42)
    out = {}
    for l in range(n_layers):
        for q in range(n_qubits):
            out[f"RY_L{l}_Q{q}"] = np.random.uniform(-np.pi, np.pi)
            out[f"RZ_L{l}_Q{q}"] = np.random.uniform(-np.pi, np.pi)
    return out

def _get_or_init_params_realamp(n_qubits, n_layers, params):
    # Real Amplitudes: each (layer, qubit) has only RY
    if params is not None:
        return params
    np.random.seed(24)
    out = {}
    for l in range(n_layers):
        for q in range(n_qubits):
            out[f"RY_L{l}_Q{q}"] = np.random.uniform(-np.pi, np.pi)
    return out

def append_ansatz_hwe(circuit, n_layers, params=None):
    """
    Appends HEA-style layers (RY,RZ + CX chain) to an EXISTING circuit.
    Returns (circuit, final_params_used)
    """
    n_qubits = len(circuit.qubits)
    params = _get_or_init_params_hwe(n_qubits, n_layers, params)

    for l in range(n_layers):
        for q in range(n_qubits):
            circuit.components.append({
                "id": f"RY_L{l}_Q{q}",
                "type": "RY",
                "qubit_targets": [f"q{q}"],
                "parameters": {"theta": params[f"RY_L{l}_Q{q}"]}
            })
            circuit.components.append({
                "id": f"RZ_L{l}_Q{q}",
                "type": "RZ",
                "qubit_targets": [f"q{q}"],
                "parameters": {"theta": params[f"RZ_L{l}_Q{q}"]}
            })

        for q in range(n_qubits - 1):
            circuit.components.append({
                "id": f"CX_L{l}_{q}_{q+1}",
                "type": "Controlled-NOT",
                "qubit_targets": [f"q{q}", f"q{q+1}"]
            })

    return circuit, params

def append_ansatz_real_amp(circuit, n_layers, params=None):
    """
    Appends Real Amplitudes (RY + CX chain) to an EXISTING circuit.
    Returns (circuit, final_params_used)
    """
    n_qubits = len(circuit.qubits)
    params = _get_or_init_params_realamp(n_qubits, n_layers, params)

    for l in range(n_layers):
        for q in range(n_qubits):
            circuit.components.append({
                "id": f"RY_L{l}_Q{q}",
                "type": "RY",
                "qubit_targets": [f"q{q}"],
                "parameters": {"theta": params[f"RY_L{l}_Q{q}"]}
            })

        for q in range(n_qubits - 1):
            circuit.components.append({
                "id": f"CX_L{l}_{q}_{q+1}",
                "type": "Controlled-NOT",
                "qubit_targets": [f"q{q}", f"q{q+1}"]
            })

    return circuit, params
