# qmlroot/qml/qmlcir/feature_maps.py
import numpy as np
from CircuitObject import CircuitObject

def _base_circuit(n_qubits, name="circuit"):
    c = CircuitObject(name)
    c.qubits = [{"id": f"q{i}", "index": i} for i in range(n_qubits)]
    c.classical_registers = [{"id": f"c{i}", "index": i} for i in range(n_qubits)]
    c.components = []
    return c

def _get_entanglement_pairs(n_qubits, entanglement):
    """Get list of (i,j) pairs for entanglement based on entanglement type."""
    pairs = []

    if entanglement == "linear":
        # Adjacent qubits only
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))
    elif entanglement == "circular":
        # Adjacent + wrap around
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))
        if n_qubits > 2:  # Only add circular if more than 2 qubits
            pairs.append((n_qubits-1, 0))
    elif entanglement == "pairwise":
    # Pair-wise (skip-1, skip-2, etc.)
    # Example: (0,2), (1,3), (2,4)...
        for i in range(n_qubits):
            for j in range(i + 2, n_qubits):
                pairs.append((i, j))
    elif entanglement == "full":
        # All pairs
        for i in range(n_qubits):
            for j in range(i+1, n_qubits):
                pairs.append((i, j))
    elif entanglement is None or entanglement == "none":
        # No entanglement
        pass
    else:
        # Default to linear
        for i in range(n_qubits - 1):
            pairs.append((i, i+1))

    return pairs

# ----------------------------------------------------------------
def build_feature_map_ry(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)
    entanglement = config.get("entanglement", "linear")

    c = _base_circuit(n_qubits, "RY_FeatureMap")

    for i, x in enumerate(data):
        c.components.append({
            "id": f"RY_{i}",
            "type": "RY",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # Add entanglement based on type
    entangle_pairs = _get_entanglement_pairs(n_qubits, entanglement)
    for i, j in entangle_pairs:
        c.components.append({
            "id": f"CX_{i}_{j}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"]
        })

    for i in range(n_qubits):
        c.components.append({
            "id": f"M{i}",
            "type": "Measurement",
            "qubit_targets": [f"q{i}"],
            "classical_output_register": [f"c{i}"]
        })
    return c


# ----------------------------------------------------------------
def build_feature_map_angle(config):
    """
    Angle encoding feature map.

    config keys:
      - n_qubits: int (optional)
      - data: iterable of feature values
      - scale: float (default pi)
      - entanglement: str (optional)
      - rotation: 'rx'|'ry'|'rz' (default 'ry')
    """
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)
    entanglement = config.get("entanglement", "linear")
    rotation = (config.get("rotation") or "ry").lower()

    c = _base_circuit(n_qubits, "Angle_FeatureMap")

    gate_type = "RY"
    if rotation == "rx":
        gate_type = "RX"
    elif rotation == "rz":
        gate_type = "RZ"

    # Single-qubit rotations encoding each feature as an angle
    for i, x in enumerate(data):
        c.components.append({
            "id": f"{gate_type}_{i}",
            "type": gate_type,
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # Optional entanglement (same semantics as other maps)
    entangle_pairs = _get_entanglement_pairs(n_qubits, entanglement)
    for i, j in entangle_pairs:
        c.components.append({
            "id": f"CX_{i}_{j}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"]
        })

    # Measurements
    for i in range(n_qubits):
        c.components.append({
            "id": f"M{i}",
            "type": "Measurement",
            "qubit_targets": [f"q{i}"],
            "classical_output_register": [f"c{i}"]
        })
    return c

# ----------------------------------------------------------------
def build_feature_map_z(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)
    entanglement = config.get("entanglement", "linear")

    c = _base_circuit(n_qubits, "Z_FeatureMap")

    for i, x in enumerate(data):
        c.components.append({
            "id": f"RZ_{i}",
            "type": "RZ",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # Add entanglement based on type
    entangle_pairs = _get_entanglement_pairs(n_qubits, entanglement)
    for i, j in entangle_pairs:
        c.components.append({
            "id": f"CX_{i}_{j}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"]
        })

    for i in range(n_qubits):
        c.components.append({
            "id": f"M{i}",
            "type": "Measurement",
            "qubit_targets": [f"q{i}"],
            "classical_output_register": [f"c{i}"]
        })
    return c

# ----------------------------------------------------------------
def build_feature_map_zz(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)

    c = _base_circuit(n_qubits, "ZZ_FeatureMap")

    # 1️⃣ H layer
    for i in range(n_qubits):
        c.components.append({
            "id": f"H_{i}",
            "type": "Hadamard",
            "qubit_targets": [f"q{i}"]
        })

    # 2️⃣ Single RZ encoding
    for i, x in enumerate(data):
        c.components.append({
            "id": f"RZ_{i}",
            "type": "RZ",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # 3️⃣ Pairwise ZZ entangling (CX-RZ-CX)
    for i in range(n_qubits - 1):
        xi, xj = data[i], data[i+1]
        c.components.append({
            "id": f"CX_{i}_{i+1}_1",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"]
        })
        c.components.append({
            "id": f"RZ_corr_{i}_{i+1}",
            "type": "RZ",
            "qubit_targets": [f"q{i+1}"],
            "parameters": {"theta": 2 * scale * xi * xj}
        })
        c.components.append({
            "id": f"CX_{i}_{i+1}_2",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"]
        })

    # 4️⃣ Measurements
    for i in range(n_qubits):
        c.components.append({
            "id": f"M{i}",
            "type": "Measurement",
            "qubit_targets": [f"q{i}"],
            "classical_output_register": [f"c{i}"]
        })
    return c

# ----------------------------------------------------------------
def build_feature_map_pauli(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)
    entanglement = config.get("entanglement", "linear")

    c = _base_circuit(n_qubits, "Pauli_FeatureMap")

    # Start with single-qubit encodings
    for i, x in enumerate(data):
        c.components.append({
            "id": f"RZ_{i}",
            "type": "RZ",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # Pairwise ZZ-style correlations based on entanglement type
    entangle_pairs = _get_entanglement_pairs(n_qubits, entanglement)
    for i, j in entangle_pairs:
        xi, xj = data[i], data[j]
        c.components.append({
            "id": f"CX_{i}_{j}_1",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"]
        })
        c.components.append({
            "id": f"RZ_corr_{i}_{j}",
            "type": "RZ",
            "qubit_targets": [f"q{j}"],
            "parameters": {"theta": scale * xi * xj}
        })
        c.components.append({
            "id": f"CX_{i}_{j}_2",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"]
        })

    for i in range(n_qubits):
        c.components.append({
            "id": f"M{i}",
            "type": "Measurement",
            "qubit_targets": [f"q{i}"],
            "classical_output_register": [f"c{i}"]
        })
    return c
