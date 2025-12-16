# qmlsim/api/simulator.py
from typing import Optional, Union
from .circuit import Circuit, CircuitObj
from ..core import validate
from ..interop.qasm_export import to_qasm3
from ..core.executor import run_qasm3

def run(circuit: Union[Circuit, CircuitObj, str],
        shots: int = 1024,
        seed: Optional[int] = 123,
        return_state: bool = False):
    """
    Accepts Circuit/CircuitObj/QASM3 str. Returns (counts, state, info).
    """
    if isinstance(circuit, Circuit):
        circ_obj = circuit.to_obj()
    elif isinstance(circuit, CircuitObj):
        circ_obj = circuit
    elif isinstance(circuit, str):
        return run_qasm3(circuit, shots=shots, seed=seed, return_state=return_state)
    else:
        raise TypeError("Unsupported circuit type.")

    validate.validate_circuit(circ_obj)
    qasm = to_qasm3(circ_obj, include_measure_bits=True)
    return run_qasm3(qasm, shots=shots, seed=seed, return_state=return_state)
