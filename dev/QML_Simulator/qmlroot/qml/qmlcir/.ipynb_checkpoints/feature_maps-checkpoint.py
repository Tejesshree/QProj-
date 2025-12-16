# qmlroot/qml/qmlcir/feature_maps.py
import numpy as np
from qmlroot.CircuitObject import CircuitObject

def _base_circuit(n_qubits, name="circuit"):
    c = CircuitObject(name)
    c.qubits = [{"id": f"q{i}", "index": i} for i in range(n_qubits)]
    c.classical_registers = [{"id": f"c{i}", "index": i} for i in range(n_qubits)]
    c.components = []
    return c

# ----------------------------------------------------------------
def build_feature_map_ry(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)

    c = _base_circuit(n_qubits, "RY_FeatureMap")

    for i, x in enumerate(data):
        c.components.append({
            "id": f"RY_{i}",
            "type": "RY",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    for i in range(n_qubits - 1):
        c.components.append({
            "id": f"CX_{i}_{i+1}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"]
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
def build_feature_map_z(config):
    n_qubits = config.get("n_qubits", len(config.get("data", [])))
    data = np.array(config.get("data", np.zeros(n_qubits)))
    scale = config.get("scale", np.pi)

    c = _base_circuit(n_qubits, "Z_FeatureMap")

    for i, x in enumerate(data):
        c.components.append({
            "id": f"RZ_{i}",
            "type": "RZ",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    for i in range(n_qubits - 1):
        c.components.append({
            "id": f"CX_{i}_{i+1}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"]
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

    c = _base_circuit(n_qubits, "Pauli_FeatureMap")

    # Start with single-qubit encodings
    for i, x in enumerate(data):
        c.components.append({
            "id": f"RZ_{i}",
            "type": "RZ",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": scale * x}
        })

    # All-pair ZZ-style correlations (simple version)
    for i in range(n_qubits):
        for j in range(i + 1, n_qubits):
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
