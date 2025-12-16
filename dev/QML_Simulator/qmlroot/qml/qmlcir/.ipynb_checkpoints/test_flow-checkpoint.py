# qmlroot/qml/qmlcir/test_flow.py
from qmlroot.qml.qmlcir.circuit_generator import generate_circuit
from qmlroot.simulator import simulator
import numpy as np

# ------------------------------
demo_configs = [
    {"mode": "feature_map", "type": "ry_feature_map", "n_qubits": 3, "data": np.random.rand(3).tolist()},
    {"mode": "feature_map", "type": "z_feature_map",  "n_qubits": 3, "data": np.random.rand(3).tolist()},
    {"mode": "feature_map", "type": "zz_feature_map", "n_qubits": 3, "data": np.random.rand(3).tolist()},
    {"mode": "feature_map", "type": "pauli_feature_map", "n_qubits": 3, "data": np.random.rand(3).tolist()},
    {"mode": "ansatz", "type": "hea_ansatz", "n_qubits": 3, "n_layers": 2},
    {"mode": "ansatz", "type": "real_amp_ansatz", "n_qubits": 3, "n_layers": 2}
]

for cfg in demo_configs:
    print("\n" + "="*60)
    print(f"Running demo for {cfg['type']} ({cfg['mode']})")
    circ = generate_circuit(cfg)
    state, clbits, metrics = simulator.run_circuit(circ)
    print("Final statevector (rounded):", np.round(state, 3))
    print("Measurement results:", clbits)
    metrics.summary()
    print("="*60)
