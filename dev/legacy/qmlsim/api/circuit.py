# qmlsim/api/circuit.py
from dataclasses import dataclass, field
from typing import List

@dataclass(frozen=True)
class Op:
    name: str
    targets: List[int]
    controls: List[int] = field(default_factory=list)

@dataclass(frozen=True)
class CircuitObj:
    n_qubits: int
    ops: List[Op]

class Circuit:
    """User-facing builder. MVP gates: H, CNOT, MEASURE(all)."""
    def __init__(self, n_qubits: int):
        if n_qubits != 2:
            raise ValueError("MVP supports exactly 2 qubits.")
        self.n_qubits = n_qubits
        self._ops: List[Op] = []

    def h(self, q: int):
        self._ops.append(Op(name="H", targets=[q])); return self

    def cnot(self, control: int, target: int):
        self._ops.append(Op(name="CNOT", targets=[target], controls=[control])); return self

    def measure_all(self):
        self._ops.append(Op(name="MEASURE", targets=list(range(self.n_qubits)))); return self

    def add(self, name: str, targets: List[int], controls: List[int] = None):
        self._ops.append(Op(name=name, targets=targets, controls=controls or [])); return self

    def to_obj(self) -> CircuitObj:
        return CircuitObj(n_qubits=self.n_qubits, ops=list(self._ops))
