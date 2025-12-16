# test_simulator_backend.py
import numpy as np
from qmlroot.CircuitObject import CircuitObject
from qmlroot.simulator import simulator

# Helper to quickly create a circuit with given gates
def make_circuit(n_qubits, gate_list):
    c = CircuitObject("test_circuit")
    # Create qubits manually since add_qubit() doesn't exist
    c.qubits = [{"id": f"q{i}", "index": i} for i in range(n_qubits)]
    c.classical_registers = [{"id": f"c{i}", "index": i} for i in range(n_qubits)]
    c.components = []

    # Add gates
    for g in gate_list:
        c.components.append({
            "id": g.get("type"),
            "type": g.get("type"),
            "qubit_targets": g.get("qubit_targets"),
            "parameters": g.get("parameters", {}),
            # Minimal compatibility for measurement gate
            "classical_output_register": ["c0"]
            if g.get("type") == "Measurement" else [],
        })
    return c


# ---------------- TEST 1 ----------------
print("\n[TEST 1] H on |0> → |+>")
circ1 = make_circuit(1, [
    {"type": "Hadamard", "qubit_targets": ["q0"]},
    {"type": "Measurement", "qubit_targets": ["q0"]}
])
state, clbits, metrics = simulator.run_circuit(circ1)
print("Statevector:", np.round(state, 3))
print("Clbits:", clbits)
print("Metrics:", metrics)

# ---------------- TEST 2 ----------------
print("\n[TEST 2] H(q0) + CX(q0,q1) → Bell state")
circ2 = make_circuit(2, [
    {"type": "Hadamard", "qubit_targets": ["q0"]},
    {"type": "Controlled-NOT", "qubit_targets": ["q0", "q1"]},
])
state, clbits, metrics = simulator.run_circuit(circ2)
print("Statevector:", np.round(state, 3))
expected = np.array([1/np.sqrt(2), 0, 0, 1/np.sqrt(2)])
if np.allclose(np.abs(state), np.abs(expected), atol=1e-3):
    print("✅ Bell state looks correct")
else:
    print("❌ Bell state amplitudes are off")

# ---------------- TEST 3 ----------------
print("\n[TEST 3] RY(pi/2) on |0>")
theta = np.pi/2
circ3 = make_circuit(1, [
    {"type": "RY", "qubit_targets": ["q0"], "parameters": {"theta": theta}},
])
state, clbits, metrics = simulator.run_circuit(circ3)
expected_state = np.array([np.cos(theta/2), np.sin(theta/2)])
print("Statevector:", np.round(state, 3))
print("Expected:", np.round(expected_state, 3))
if np.allclose(state, expected_state, atol=1e-3):
    print("✅ RY gate works correctly")
else:
    print("❌ RY gate mismatch")

# ---------------- TEST 4 ----------------
print("\n[TEST 4] ⟨Z⟩ expectation value sanity check")
def exp_z(state):
    z = np.array([[1,0],[0,-1]])
    return np.real(np.vdot(state, z @ state))
ket0 = np.array([1,0])
ket1 = np.array([0,1])
ket_plus = np.array([1/np.sqrt(2),1/np.sqrt(2)])
print("|0> ->", exp_z(ket0), "expected +1")
print("|1> ->", exp_z(ket1), "expected -1")
print("|+> ->", exp_z(ket_plus), "expected 0")
