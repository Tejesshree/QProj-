# qmlsim/core/executor.py
from typing import Optional
from .backend import StateVector
from .measure import sample_counts
from .gates_min import get_gate
import re

QASM_LINE = re.compile(r"^\s*([a-z]+)\s*(.*?);\s*$", re.IGNORECASE)

def run_qasm3(qasm: str, shots: int = 0, seed: Optional[int] = None, return_state: bool = False):
    n_qubits = 2  # MVP
    sv = StateVector(n_qubits)

    lines = [ln.strip() for ln in qasm.splitlines() if ln.strip()]
    for ln in lines:
        low = ln.lower()
        if low.startswith(("openqasm","include","qubit","bit")):
            continue

        m = QASM_LINE.match(ln)
        if not m:
            raise ValueError(f"Unrecognized QASM line: {ln}")
        op, args = m.group(1).lower(), m.group(2)

        if op == "measure":
            continue  # sampling at end

        # parse indices (supports 1 or 2)
        qs = [int(x) for x in re.findall(r"q\s*\[\s*(\d+)\s*\]", args, re.IGNORECASE)]
        gate = get_gate(op)  # 'h', 'x', 'cx' all resolve

        # arity routing: for CNOT, args order is control, target
        if gate.targets == 1 and gate.controls == 0 and len(qs) == 1:
            targets, controls = [qs[0]], []
        elif gate.targets == 1 and gate.controls == 1 and len(qs) == 2:
            controls, targets = [qs[0]], [qs[1]]
        else:
            raise ValueError(f"Bad arity for {gate.name}: got indices {qs}")

        gate.apply_fn(sv, targets, controls)

    probs = sv.probs()
    counts = sample_counts(probs, shots, seed, n_qubits) if shots and shots > 0 else None
    state = sv.snapshot() if return_state else None
    info = {"shots": shots, "seed": seed, "n_qubits": n_qubits, "dtype": str(sv.psi.dtype)}
    return counts, state, info

def _parse_single_index(arg: str) -> int:
    m = re.search(r"q\s*\[\s*(\d+)\s*\]", arg, re.IGNORECASE)
    if not m:
        raise ValueError(f"Bad single index: {arg}")
    return int(m.group(1))

def _parse_two_indices(arg: str) -> tuple[int,int]:
    ms = re.findall(r"q\s*\[\s*(\d+)\s*\]", arg, re.IGNORECASE)
    if len(ms) != 2:
        raise ValueError(f"Bad two indices: {arg}")
    return int(ms[0]), int(ms[1])
