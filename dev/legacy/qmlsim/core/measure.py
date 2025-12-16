# qmlsim/core/measure.py
import numpy as np

def format_bitstring(index: int, n_qubits: int) -> str:
    # Little-endian to human: print q_{n-1} ... q0 left-to-right - changed
    bits = format(index, f"0{n_qubits}b")
    return bits

def sample_counts(probs, shots: int, seed: int | None, n_qubits: int):
    rng = np.random.default_rng(seed)
    outcomes = rng.choice(len(probs), size=shots, p=probs)
    counts = {}
    for o in outcomes:
        b = format_bitstring(o, n_qubits)
        counts[b] = counts.get(b, 0) + 1
    return counts
