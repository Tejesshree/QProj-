# qmlroot/qml/qmlcir/expectation.py
import numpy as np

def expectation_z_single_qubit(state, qubit_index, n_qubits):
    """
    Compute <Z> on one qubit: +1 means mostly |0>, -1 means mostly |1>.
    """
    Z = np.array([[1,0],[0,-1]], dtype=complex)

    # Build full operator I ⊗ ... ⊗ Z ⊗ ... ⊗ I
    full_op = 1
    for i in range(n_qubits):
        full_op = np.kron(full_op, Z if i == qubit_index else np.eye(2, dtype=complex))

    val = np.vdot(state, full_op @ state).real
    return float(val)

def prob_qubit_one_from_counts(clbits_hist, classical_id):
    """
    Given measurement histogram for a particular classical register:
    {'0': 560, '1':464} → P(1) = 464 / (560+464)
    """
    counts = clbits_hist.get(classical_id, {})
    total = sum(counts.values()) if counts else 1
    ones = counts.get('1', 0)
    return ones / total
