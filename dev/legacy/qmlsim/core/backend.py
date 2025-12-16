# qmlsim/core/backend.py
import numpy as np

class StateVector:
    """Little-endian indexing: q0 is LSB in basis index."""
    def __init__(self, n_qubits: int, dtype=np.complex128):
        self.n = n_qubits
        self.N = 1 << n_qubits
        self.psi = np.zeros(self.N, dtype=dtype)
        self.psi[0] = 1.0  # |00...0>

    def apply_h(self, target: int):
        half = 1 << target
        for base in range(0, self.N, half << 1):
            for i in range(half):
                i0 = base + i
                i1 = i0 + half
                a0, a1 = self.psi[i0], self.psi[i1]
                self.psi[i0] = (a0 + a1) / np.sqrt(2)
                self.psi[i1] = (a0 - a1) / np.sqrt(2)

    def apply_cx(self, control: int, target: int):
        c_mask = 1 << control
        t_mask = 1 << target
        for i in range(self.N):
            if (i & c_mask) and not (i & t_mask):
                j = i | t_mask
                self.psi[i], self.psi[j] = self.psi[j], self.psi[i]
    def apply_z(self, target: int):
        mask = 1 << target
        for i in range(self.N):
            if i & mask:
                self.psi[i] *= -1
                
    def apply_x(self, target: int):
    	t_mask = 1 << target
    	for i in range(self.N):
            j = i ^ t_mask
            if j > i:  
            	self.psi[i], self.psi[j] = self.psi[j], self.psi[i]



    def probs(self):
        p = (self.psi.conj() * self.psi).real
        s = p.sum()
        return p / s if s != 0 else p

    def snapshot(self):
        return self.psi.copy()
