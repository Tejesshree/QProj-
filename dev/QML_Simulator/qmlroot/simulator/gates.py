import numpy as np
import random

# GATE MATRICES
h = (1/np.sqrt(2)) * np.array([[1, 1], [1, -1]], dtype=complex)
x = np.array([[0, 1], [1, 0]], dtype=complex)
y = np.array([[0, -1j], [1j, 0]], dtype=complex)
z = np.array([[1, 0], [0, -1]], dtype=complex)
s = np.array([[1, 0], [0, 1j]], dtype=complex)
t = np.array([[1, 0], [0, np.exp(1j*np.pi/4)]], dtype=complex)
sdg = np.array([[1, 0], [0, -1j]], dtype=complex)
tdg = np.array([[1, 0], [0, np.exp(-1j*np.pi/4)]], dtype=complex)

def rx(theta):
    return np.array([[np.cos(theta/2), -1j*np.sin(theta/2)],
                     [-1j*np.sin(theta/2), np.cos(theta/2)]], dtype=complex)
def ry(theta):
    return np.array([[np.cos(theta/2), -np.sin(theta/2)],
                     [np.sin(theta/2), np.cos(theta/2)]], dtype=complex)
def rz(theta):
    return np.array([[np.exp(-1j*theta/2), 0],
                     [0, np.exp(1j*theta/2)]], dtype=complex)
def u3(theta, phi, lam):
    return np.array([[np.cos(theta/2), -np.exp(1j*lam)*np.sin(theta/2)],
                     [np.exp(1j*phi)*np.sin(theta/2), np.exp(1j*(phi+lam))*np.cos(theta/2)]], dtype=complex)
def u2(phi, lam):
    # U2 gate - U3(pi/2, phi, lam)
    return u3(np.pi/2, phi, lam)
def u1(lam):
    # U1 gate - U3(0, 0, lam)
    return u3(0, 0, lam)

cx = np.array([[1,0,0,0],
               [0,1,0,0],
               [0,0,0,1],
               [0,0,1,0]], dtype=complex)
cz = np.array([[1,0,0,0],
               [0,1,0,0],
               [0,0,1,0],
               [0,0,0,-1]], dtype=complex)
swap = np.array([[1,0,0,0],
                 [0,0,1,0],
                 [0,1,0,0],
                 [0,0,0,1]], dtype=complex)
def crx(theta):
    return np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, np.cos(theta/2), -1j*np.sin(theta/2)],
        [0, 0, -1j*np.sin(theta/2), np.cos(theta/2)]
    ], dtype=complex)
def cry(theta):
    return np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, np.cos(theta/2), -np.sin(theta/2)],
        [0, 0, np.sin(theta/2), np.cos(theta/2)]
    ], dtype=complex)
def crz(theta):
    return np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, np.exp(-1j*theta/2), 0],
        [0, 0, 0, np.exp(1j*theta/2)]
    ], dtype=complex)

def m_projective(state, target):
    mask = 1 << target
    p0 = sum(abs(state[i])**2 for i in range(len(state)) if (i & mask) == 0)
    p1 = 1 - p0

    outcome = 0 if random.random() < p0 else 1

    new_state = np.copy(state)
    for i in range(len(state)):
        if ((i >> target) & 1) != outcome:
            new_state[i] = 0

    norm = np.linalg.norm(new_state)
    if norm > 0:
        new_state /= norm

    return outcome, new_state
def m_probabilities(state, target):
    mask = 1 << target
    p0 = sum(abs(state[i])**2 for i in range(len(state)) if (i & mask) == 0)
    p1 = 1 - p0

    return {0: p0, 1: p1}
def m_shots(state, targets, shots=1024):
    n_qubits = int(np.log2(len(state)))
    probs = np.abs(state) ** 2
    basis_indices = np.random.choice(len(state), size=shots, p=probs)
    
    hist = {}
    for idx in basis_indices:
        # Building target bitstring
        bits = ''.join(str((idx >> (n_qubits - 1 - q)) & 1) for q in targets)
        hist[bits] = hist.get(bits, 0) + 1
    
    return hist

GATE_MAP = {
    # 1 qubit gates
    "Hadamard": h,
    "Pauli-X": x,
    "Pauli-Y": y,
    "Pauli-Z": z,
    "S": s,
    "T": t,
    "Sdg": sdg,
    "Tdg": tdg,

    # Parameterized gates
    "RX": rx,
    "RY": ry,
    "RZ": rz,
    "U3": u3,
    "U2": u2,
    "U1": u1,
    
    # 2 qubit gates
    "Controlled-NOT": cx,
    "Controlled-Z": cz, 
    "SWAP": swap,

    # Parameterized 2-qubit gates (controlled rotations)
    "Controlled-RX": crx,
    "Controlled-RY": cry, 
    "Controlled-RZ": crz,

    # to be expanded for each measurement type
    "Measurement": m_shots
}