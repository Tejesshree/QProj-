# qmlsim/core/gates_min.py
from __future__ import annotations
from typing import Callable, Dict, List, Sequence

# Types
ApplyFn = Callable[..., None]
EmitFn  = Callable[[Sequence[int], Sequence[int]], List[str]]

class Gate:
    def __init__(self, name: str, targets: int, controls: int, apply_fn: ApplyFn, emit: EmitFn, aliases=()):
        self.name = name
        self.targets = targets
        self.controls = controls
        self.apply_fn = apply_fn
        self.emit = emit
        self.aliases = tuple(a.lower() for a in aliases)

# QASM emit helpers
def _emit_unary(m, t, c): return [f"{m} q[{t[0]}];"]
def _emit_cx(t, c):       return [f"cx q[{c[0]}], q[{t[0]}];"]

# Build the registry once
def build_registry():
    from .backend import StateVector  # local import to avoid cycle

    reg: Dict[str, Gate] = {}

    def reg_gate(g: Gate):
        reg[g.name.upper()] = g
        for a in (g.name, *g.aliases):
            reg[a.lower()] = g

    reg_gate(Gate("H", 1, 0,
        apply_fn=lambda sv, t, c: sv.apply_h(t[0]),
        emit     =lambda t, c: _emit_unary("h", t, c),
        aliases=("hadamard",)
    ))

    reg_gate(Gate("X", 1, 0,
        apply_fn=lambda sv, t, c: sv.apply_x(t[0]),
        emit     =lambda t, c: _emit_unary("x", t, c),
        aliases=("pauli-x","not")
    ))

    reg_gate(Gate("CNOT", 1, 1,
        apply_fn=lambda sv, t, c: sv.apply_cx(c[0], t[0]),
        emit     =_emit_cx,
        aliases=("cx","controlled-not")
    ))

    return reg

REG = build_registry()

def get_gate(key: str) -> Gate:
    k1 = key.upper()
    k2 = key.lower()
    if k1 in REG: return REG[k1]
    if k2 in REG: return REG[k2]
    raise KeyError(f"Unknown gate: {key}")
