import numpy as np

def init_state(n_qubits):
    state = np.zeros(2**n_qubits, dtype=complex)
    state[0] = 1.0
    return state

def apply_gate(state, gate, targets, n_qubits):
    new_state = np.zeros_like(state, dtype=complex)

    if len(targets) == 1:
        target = targets[0]
        for i in range(len(state)):
            bit = (i >> (n_qubits - 1 - target)) & 1
            for j in range(2):
                idx = (i & ~(1 << (n_qubits - 1 - target))) | (j << (n_qubits - 1 - target))
                new_state[idx] += gate[j, bit] * state[i]

        return new_state
    else:
        t1, t2 = targets
        for i in range(len(state)):
            b1 = (i >> (n_qubits - 1 - t1)) & 1
            b2 = (i >> (n_qubits - 1 - t2)) & 1

            for j1 in range(2):
                for j2 in range(2):
                    idx = (i & ~(1 << (n_qubits - 1 - t1))) | (j1 << (n_qubits - 1 - t1))
                    idx = (idx & ~(1 << (n_qubits - 1 - t2))) | (j2 << (n_qubits - 1 - t2))
                    new_state[idx] += gate[j1*2 + j2, b1*2 + b2] * state[i]

        return new_state