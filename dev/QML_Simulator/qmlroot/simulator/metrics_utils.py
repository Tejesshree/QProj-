# qmlroot/simulator/metrics_utils.py
from __future__ import annotations
import numpy as np
from typing import Sequence

def normalize_state(vec: np.ndarray) -> np.ndarray:
    nrm = np.linalg.norm(vec)
    return vec if nrm == 0 else vec / nrm

def state_fidelity(a: np.ndarray, b: np.ndarray) -> float:
    """Fidelity |<a|b>|^2 (auto-normalizes inputs)."""
    a_n = normalize_state(a)
    b_n = normalize_state(b)
    return float(np.abs(np.vdot(a_n, b_n))**2)

def pairwise_fidelity_sample(states: Sequence[np.ndarray], n_pairs: int, seed: int | None = 1234):
    """
    Sample pairwise fidelities among a list/array of statevectors.
    Returns np.ndarray of fidelities of length n_pairs.
    """
    rng = np.random.default_rng(seed)
    m = len(states)
    if m < 2 or n_pairs <= 0:
        return np.zeros(0, dtype=float)

    idx_i = rng.integers(0, m, size=n_pairs)
    idx_j = rng.integers(0, m, size=n_pairs)
    fids = np.empty(n_pairs, dtype=float)
    for k in range(n_pairs):
        fids[k] = state_fidelity(states[idx_i[k]], states[idx_j[k]])
    return fids

def expressibility_from_fidelities(fids: np.ndarray) -> float:
    """Proxy: 1 - mean fidelity."""
    if fids.size == 0:
        return 0.0
    return float(1.0 - np.mean(fids))
