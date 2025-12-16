# qmlroot/qml/qmlcir/ansatz_builders.py
import numpy as np
from CircuitObject import CircuitObject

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


def _get_entanglement_pairs(n_qubits, entanglement_pattern):
    """Get list of (i,j) pairs for entanglement based on pattern type."""
    pairs = []
    
    if entanglement_pattern == "linear":
        # Adjacent qubits only
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))
    elif entanglement_pattern == "circular":
        # Adjacent + wrap around
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))
        if n_qubits > 2:  # Only add circular if more than 2 qubits
            pairs.append((n_qubits-1, 0))
    elif entanglement_pattern == "pairwise":
        # Pair-wise (skip-1, skip-2, etc.)
        for i in range(n_qubits):
            for j in range(i + 2, n_qubits):
                pairs.append((i, j))
    elif entanglement_pattern == "full":
        # All pairs
        for i in range(n_qubits):
            for j in range(i+1, n_qubits):
                pairs.append((i, j))
    elif entanglement_pattern is None or entanglement_pattern == "none":
        # No entanglement
        pass
    else:
        # Default to linear
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))
    
    return pairs


def _get_or_init_params_twolocal(n_qubits, n_layers, num_rotation_gates, params):
    """
    Initialize TwoLocal parameters.
    num_rotation_gates: number of rotation gates per qubit per layer (e.g., 1 for RY, 2 for RY+RZ, etc.)
    Total params = n_qubits * num_rotation_gates * n_layers
    """
    if params is not None:
        return params
    np.random.seed(42)
    out = {}
    for l in range(n_layers):
        for q in range(n_qubits):
            for r in range(num_rotation_gates):
                out[f"ROT_L{l}_Q{q}_R{r}"] = np.random.uniform(-np.pi, np.pi)
    return out


def append_ansatz_twolocal(
    circuit,
    n_layers=2,
    rotation_gates=None,  # e.g. ["RY", "RZ"] or just "RY"
    entanglement_gate="CX",
    entanglement_pattern="linear",
    params=None
):
    """
    Appends TwoLocal ansatz to an EXISTING circuit.
    
    Args:
        circuit: CircuitObject to append to
        n_layers: number of repetitions
        rotation_gates: single gate string (e.g., "RY") or list of gates (e.g., ["RY", "RZ"])
                       If list, each qubit gets all gates in sequence per layer.
        entanglement_gate: "CX", "CZ", or "CRX" (control-qubit rotation gate)
        entanglement_pattern: "linear", "circular", "pairwise", "full", "none"
        params: pre-initialized param dict, or None to auto-init
    
    Returns: (circuit, params_used)
    """
    n_qubits = len(circuit.qubits)
    
    # Normalize rotation_gates to list
    if isinstance(rotation_gates, str):
        rotation_gates = [rotation_gates]
    elif rotation_gates is None:
        rotation_gates = ["RY"]  # Default
    
    num_rotation_gates = len(rotation_gates)
    params = _get_or_init_params_twolocal(n_qubits, n_layers, num_rotation_gates, params)
    
    entangle_pairs = _get_entanglement_pairs(n_qubits, entanglement_pattern)
    
    gate_map = {
        "RX": "RX",
        "RY": "RY",
        "RZ": "RZ",
    }
    entanglement_gate_map = {
        "CX": "Controlled-NOT",
        "CZ": "CZ",
        "CRX": "Controlled-RX",
    }
    
    for l in range(n_layers):
        # --- Rotation Block ---
        for q in range(n_qubits):
            for r, rot_gate in enumerate(rotation_gates):
                gate_type = gate_map.get(rot_gate, "RY")
                param_key = f"ROT_L{l}_Q{q}_R{r}"
                circuit.components.append({
                    "id": f"{gate_type}_L{l}_Q{q}_R{r}",
                    "type": gate_type,
                    "qubit_targets": [f"q{q}"],
                    "parameters": {"theta": params[param_key]}
                })
        
        # --- Entangling Block ---
        for i, j in entangle_pairs:
            if entanglement_gate == "CX":
                circuit.components.append({
                    "id": f"CX_L{l}_{i}_{j}",
                    "type": "Controlled-NOT",
                    "qubit_targets": [f"q{i}", f"q{j}"]
                })
            elif entanglement_gate == "CZ":
                circuit.components.append({
                    "id": f"CZ_L{l}_{i}_{j}",
                    "type": "CZ",
                    "qubit_targets": [f"q{i}", f"q{j}"]
                })
            elif entanglement_gate == "CRX":
                # CRX: control qubit is i, target is j, rotation parameter based on i
                # We'll use a fixed angle or a parameter from ansatz
                circuit.components.append({
                    "id": f"CRX_L{l}_{i}_{j}",
                    "type": "Controlled-RX",
                    "qubit_targets": [f"q{i}", f"q{j}"],
                    "parameters": {"theta": np.pi / 4}  # Fixed rotation for CRX
                })
    
    return circuit, params
