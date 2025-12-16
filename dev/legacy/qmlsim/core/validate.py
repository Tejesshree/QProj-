# qmlsim/core/validate.py
from typing import Iterable
from .gates_min import get_gate

def _in_range(idx: int, n: int) -> bool:
    return 0 <= idx < n

def validate_circuit(circ) -> None:
    n = circ.n_qubits
    if n != 2:
        raise ValueError("MVP validator: only 2 qubits supported.")

    for i, op in enumerate(circ.ops, start=1):
        name = op.name.upper()

        if name == "MEASURE":
            if not op.targets:
                raise ValueError(f"MEASURE op#{i}: no targets?")
            for q in op.targets:
                if not _in_range(q, n):
                    raise ValueError(f"MEASURE op#{i}: target out of range.")
            continue

        gate = get_gate(op.name)
        if len(op.targets) != gate.targets or len(op.controls) != gate.controls:
            raise ValueError(f"{gate.name} op#{i}: expected targets={gate.targets}, controls={gate.controls}")
        for q in (*op.targets, *op.controls):
            if not _in_range(q, n):
                raise ValueError(f"{gate.name} op#{i}: qubit index out of range.")
