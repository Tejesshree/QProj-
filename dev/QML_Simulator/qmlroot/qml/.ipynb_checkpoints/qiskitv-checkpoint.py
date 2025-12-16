# qiskit_custom_product_wine.py
import csv
import math
import numpy as np
from typing import List, Tuple
import argparse

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

# ---------- config ----------
CSV_PATH = "../../data/winequality-red.csv"
ROWS = 1                                # process first N rows

# Qubit-feature mapping (q0..q7)
FEATURE_COLS = [
    "fixed acidity",     # q0
    "citric acid",       # q1
    "volatile acidity",  # q2
    "pH",                # q3
    "sulphates",         # q4
    "residual sugar",    # q5
    "alcohol",           # q6
    "density",           # q7
]

# Column aliasing (case-insensitive)
CANON = {
    "fixed acidity": "fixed acidity",
    "volatile acidity": "volatile acidity",
    "citric acidity": "citric acid",  # alias -> canonical
    "citric acid": "citric acid",
    "pH": "pH",
    "sulphates": "sulphates",
    "residual sugar": "residual sugar",
    "alcohol": "alcohol",
    "density": "density",
}

# Custom entanglement pairs with signs; RZ applied on target j
# (i, j, sign)
PAIRS_WITH_SIGN: List[Tuple[int, int, int]] = [
    (0, 1, +1),
    (0, 2, -1),
    (0, 3, -1),
    (3, 4, -1),
    (5, 7, +1),
    (6, 7, -1),
]

# ---------- CSV helpers ----------
def load_csv_rows_with_sniff(path: str):
    with open(path, "r", encoding="utf-8") as f:
        sample = f.read(2048)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,")
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(f, dialect=dialect))

def resolve_columns(sample_keys: List[str]) -> List[str]:
    lower = {k.lower(): k for k in sample_keys}
    resolved = []
    for want in FEATURE_COLS:
        target = None
        for k_alias_in_csv, k_canon in CANON.items():
            if k_canon == want and k_alias_in_csv.lower() in lower:
                target = lower[k_alias_in_csv.lower()]
                break
        if target is None and want.lower() in lower:
            target = lower[want.lower()]
        if target is None:
            target = want
        resolved.append(target)
    return resolved

def build_minmax_scaler(rows, cols):
    lo, hi = {}, {}
    for c in cols:
        vals = []
        for r in rows:
            v = r.get(c, None)
            if v is None or v == "":
                continue
            try: vals.append(float(v))
            except: pass
        lo[c], hi[c] = (min(vals), max(vals)) if vals else (0.0, 1.0)
    return {c: (lo[c], hi[c]) for c in cols}

def scale_row_01(row, cols, scaler) -> List[float]:
    out = []
    for c in cols:
        try: x = float(row.get(c, 0.0))
        except: x = 0.0
        lo, hi = scaler[c]
        z = 0.0 if hi <= lo else (x - lo) / (hi - lo)
        z = 0.0 if z < 0 else (1.0 if z > 1.0 else z)
        out.append(z)
    return out

# ---------- circuit builder (custom product) ----------
def build_custom_product_circuit(angles_rad: List[float]) -> QuantumCircuit:
    """Qiskit circuit:
       - RY(theta_i) on qubit i
       - For (i,j,sign): CX(i, j); RZ(sign * 2*theta_i*theta_j) on j; CX(i, j)
       All in radians.
    """
    n = len(angles_rad)
    qc = QuantumCircuit(n, name="wine_featuremap_custom_product")
    for i in range(n):
        qc.ry(float(angles_rad[i]), i)
    for (i, j, sgn) in PAIRS_WITH_SIGN:
        if i >= n or j >= n:  # allow subsetting to first n qubits
            continue
        qc.cx(i, j)
        qc.rz(float(sgn) * 2.0 * float(angles_rad[i]) * float(angles_rad[j]), j)
        qc.cx(i, j)
    return qc

# ---------- printing helpers ----------
def ascii_circuit(qc: QuantumCircuit) -> str:
    return qc.draw(output="text", fold=-1, idle_wires=True).single_string()

def format_bitstring(idx: int, n: int) -> str:
    # Qiskit statevector is little-endian (q0 is LSB). For display as |q0 q1 ... q{n-1}>,
    # show big-endian bitstring b_{n-1}...b_0:
    bits = format(idx, f"0{n}b")
    return "|" + bits + ">"

def print_statevector(sv: np.ndarray, n: int, max_terms: int = None):
    # Decide whether to print all basis states or top-K by probability
    amps = sv
    probs = np.abs(amps)**2
    if max_terms is None and n <= 3:
        # print all in ascending basis order
        print("\nFeature Map Output (Statevector):")
        for i in range(2**n):
            ket = format_bitstring(i, n)
            a = amps[i]
            print(f"{ket:>5}  amplitude={a.real:+.6f}{a.imag:+.6f}j   prob={probs[i]:.6f}")
    else:
        K = max_terms or 16
        idxs = np.argsort(probs)[::-1][:K]
        print(f"\nTop {K} basis states by probability:")
        for i in idxs:
            ket = format_bitstring(i, n)
            a = amps[i]
            print(f"{ket:>5}  amplitude={a.real:+.6f}{a.imag:+.6f}j   prob={probs[i]:.6f}")

# ---------- main ----------
def main():
    ap = argparse.ArgumentParser(description="Show staged outputs for custom-product wine feature map.")
    ap.add_argument("--csv", required=True, help="Path to UCI winequality CSV (red/white).")
    ap.add_argument("--row-index", type=int, default=1, help="1-based row index to run (default: 1).")
    ap.add_argument("--qubits", type=int, default=8, help="How many leading qubits/features to use (<=8).")
    ap.add_argument("--angle-scale", type=float, default=math.pi, help="θ_i = angle_scale * x_i (radians).")
    ap.add_argument("--topk", type=int, default=16, help="If qubits>3, show top-K basis states by probability.")
    args = ap.parse_args()

    rows = load_csv_rows_with_sniff(args.csv)
    if not rows:
        raise SystemExit("No rows in CSV.")
    row_idx0 = max(0, min(len(rows)-1, args.row_index - 1))
    resolved = resolve_columns(list(rows[0].keys()))
    scaler = build_minmax_scaler(rows, resolved)

    # Normalize + angles
    norm01_full = scale_row_01(rows[row_idx0], resolved, scaler)
    n = min(max(1, args.qubits), 8)
    norm01 = norm01_full[:n]
    thetas = [args.angle_scale * v for v in norm01]  # radians

    # Build & draw circuit
    qc = build_custom_product_circuit(thetas)

    print(f"\n=== Sample {args.row_index} ===")
    print(f"Normalized features (0..1): {[round(v,4) for v in norm01]}")
    print("θ (radians):", np.array(thetas).round(4))
    print("θ (degrees):", (np.array(thetas) * 180.0 / math.pi).round(2))
    print("\nFeature Map Circuit:")
    print(ascii_circuit(qc))

    # Statevector
    sv = Statevector.from_instruction(qc).data  # little-endian order
    if n <= 3:
        print_statevector(sv, n, max_terms=None)
    else:
        print_statevector(sv, n, max_terms=args.topk)

if __name__ == "__main__":
    main()