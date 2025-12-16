# qmlsim/tools/run_cd.py
import argparse, json
import numpy as np
from qmlsim.interop.cd_import import from_cd_dict
from qmlsim.interop.qasm_export import to_qasm3
from qmlsim.api.simulator import run

def _reverse_bits(i: int, n: int) -> int:
    """Reverse n-bit integer i (for endian conversion)."""
    r = 0
    for _ in range(n):
        r = (r << 1) | (i & 1)
        i >>= 1
    return r

def reorder_statevector(state_le: np.ndarray, n_qubits: int) -> np.ndarray:
    """Reorder little-endian statevector to big-endian ordering."""
    size = 1 << n_qubits
    perm = np.fromiter((_reverse_bits(i, n_qubits) for i in range(size)),
                       int, count=size)
    return state_le[perm]

def pretty_statevector(state_be: np.ndarray, n_qubits: int, tol: float = 1e-12) -> str:
    """Format statevector amplitudes with big-endian basis labels."""
    lines = []
    for i, amp in enumerate(state_be):
        if abs(amp) < tol:
            continue  # skip zero entries for compactness
        bits = format(i, f"0{n_qubits}b")
        lines.append(f"|{bits}>: {amp}")
    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cd_json", help="Path to *-cd.json")
    ap.add_argument("--shots", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--state", action="store_true", help="Return statevector")
    args = ap.parse_args()

    with open(args.cd_json, "r", encoding="utf-8") as f:
        desc = json.load(f)

    circ = from_cd_dict(desc)
    print("==== Circuit Object ====")
    print(circ.__dict__)
    qasm = to_qasm3(circ)
    print("=== OpenQASM 3 ===")
    print(qasm)

    counts, state, info = run(circ, shots=args.shots, seed=args.seed, return_state=args.state)
    if counts is not None:
        print(f"=== Counts ({args.shots} shots) ===")
        print(counts)
    if state is not None:
        # Reorder from little-endian to big-endian for display
        n_qubits = info.get("n_qubits", int(np.log2(len(state))))
        state_be = reorder_statevector(np.array(state), n_qubits)
        print("=== Statevector (big-endian basis) ===")
        print(pretty_statevector(state_be, n_qubits))
    print("=== Run info ===")
    print(info)

if __name__ == "__main__":
    main()
