# plugins/z_gate.py
from qmlsim.core.gates import REG, GateSpec

def _emit_z(targets, controls):
    return [f"z q[{targets[0]}];"]

def register():
    from qmlsim.core.backend import StateVector
    REG.register(GateSpec(
        name="Z",
        arity_targets=1, arity_controls=0,
        apply_fn=lambda sv, t, c: sv.apply_z(t[0]),  # requires apply_z on StateVector
        qasm_mnemonic="z",
        emit_qasm=_emit_z,
        aliases=("pauli-z",)
    ))
