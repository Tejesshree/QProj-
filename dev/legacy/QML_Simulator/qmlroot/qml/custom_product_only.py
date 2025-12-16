# qmlroot/qml/custom_product_only.py
import argparse, csv, math, os, itertools
from typing import List, Tuple, Optional

import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, state_fidelity

# ---------- config ----------
FEATURE_COLS = [
    "fixed acidity", "citric acid", "volatile acidity", "pH",
    "sulphates", "residual sugar", "alcohol", "density",
]
CANON = {
    "fixed acidity":"fixed acidity",
    "volatile acidity":"volatile acidity",
    "citric acidity":"citric acid",
    "citric acid":"citric acid",
    "ph":"pH", "pH":"pH",
    "sulphates":"sulphates",
    "residual sugar":"residual sugar",
    "alcohol":"alcohol",
    "density":"density",
}
# (control i, target j, sign), apply RZ on target j between CXs
PAIRS_WITH_SIGN: List[Tuple[int,int,int]] = [
    (0,1,+1), (0,2,-1), (0,3,-1), (3,4,-1), (5,7,+1), (6,7,-1),
]

# ---------- CSV + scaling ----------
def load_csv_rows_with_sniff(path: str):
    with open(path, "r", encoding="utf-8") as f:
        sample = f.read(2048); f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,")
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(f, dialect=dialect))

def resolve_columns(sample_keys: List[str]) -> List[str]:
    lower = {k.lower(): k for k in sample_keys}
    out = []
    for want in FEATURE_COLS:
        target = None
        for alias, canon in CANON.items():
            if canon == want and alias.lower() in lower:
                target = lower[alias.lower()]; break
        if target is None and want.lower() in lower:
            target = lower[want.lower()]
        if target is None:
            target = want
        out.append(target)
    return out

def build_minmax_scaler(rows, cols):
    lo, hi = {}, {}
    for c in cols:
        vals = []
        for r in rows:
            v = r.get(c, "")
            if v != "":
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

# ---------- circuit ----------
def build_custom_product_circuit(angles_rad: List[float]) -> QuantumCircuit:
    """RY(theta_i) on qubit i; for (i,j,s): CX(i,j); RZ(s*2*theta_i*theta_j) on j; CX(i,j)."""
    n = len(angles_rad)
    qc = QuantumCircuit(n, name="custom_product")
    for i, t in enumerate(angles_rad):
        qc.ry(float(t), i)
    for (i, j, s) in PAIRS_WITH_SIGN:
        if i >= n or j >= n:
            continue
        qc.cx(i, j)
        qc.rz(float(s) * 2.0 * float(angles_rad[i]) * float(angles_rad[j]), j)
        qc.cx(i, j)
    return qc

# ---------- utilities ----------
def normalize(vec: np.ndarray) -> np.ndarray:
    nrm = np.linalg.norm(vec)
    return vec if nrm == 0 else vec / nrm

def topk_probs(sv: np.ndarray, n: int, k: int):
    probs = np.abs(sv) ** 2
    idxs = np.argsort(probs)[::-1][:k]
    labels = [("|" + format(i, f"0{n}b") + ">") for i in idxs]  # Qiskit uses little-endian basis
    return labels, probs[idxs]

def compute_expressibility(circs: List[QuantumCircuit], n_pairs: int, rng: np.random.Generator):
    """Expressibility proxy: 1 - mean pairwise fidelity (state_fidelity)."""
    states = [Statevector.from_instruction(c) for c in circs]
    m = len(states)
    # choose pairs
    max_pairs = m * (m - 1) // 2
    if n_pairs >= max_pairs:
        pairs = list(itertools.combinations(range(m), 2))
    else:
        pairs = np.column_stack([rng.integers(0, m, n_pairs), rng.integers(0, m, n_pairs)])
    fids = [state_fidelity(states[i], states[j]) for (i, j) in pairs]
    fids = np.asarray(fids, dtype=float)
    return float(1.0 - fids.mean()), fids

def save_histogram(data: np.ndarray, title: str, out_path: str):
    plt.figure(figsize=(6,4))
    bins = min(30, max(5, len(np.unique(np.round(data, 3)))))
    plt.hist(data, bins=bins, color="skyblue", edgecolor="black")
    plt.xlim(-0.05, 1.05)
    plt.xlabel("Fidelity")
    plt.ylabel("Count")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()

def save_bar_topk_probs(labels: List[str], probs: np.ndarray, out_path: str):
    plt.figure(figsize=(10,4))
    plt.bar(range(len(probs)), probs)
    plt.xticks(range(len(probs)), labels, rotation=45, ha="right")
    plt.ylabel("Probability")
    plt.title("Top basis probabilities (row 1)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()

# ---------- main ----------
def main():
    ap = argparse.ArgumentParser(description="Custom-Product feature map: row-1 demo, fidelity & expressibility (Qiskit).")
    ap.add_argument("--csv", default="data/winequality-red.csv", help="Wine CSV (UCI).")
    ap.add_argument("--qubits", type=int, default=8, help="Use first N features/qubits (<=8).")
    ap.add_argument("--angle-scale", type=float, default=math.pi, help="θ_i = angle_scale * x_i (radians).")
    ap.add_argument("--topk", type=int, default=16, help="Top-K basis states to print/plot for row 1.")
    # expressibility params
    ap.add_argument("--samples", type=int, default=200, help="#circuits for expressibility (dataset rows or random).")
    ap.add_argument("--pairs", type=int, default=1000, help="#pairs for pairwise fidelity sampling.")
    ap.add_argument("--use-data", action="store_true", help="Use dataset rows for parameters; otherwise random θ∈[0,π].")
    ap.add_argument("--save", action="store_true", help="Save figures to PNG.")
    args = ap.parse_args()

    n = min(max(1, args.qubits), 8)
    rng = np.random.default_rng(1234)

    # ---- load + scale row 1 (for the demo printout) ----
    rows = load_csv_rows_with_sniff(args.csv)
    if not rows:
        raise SystemExit(f"No rows in {args.csv}")
    resolved = resolve_columns(list(rows[0].keys()))
    scaler = build_minmax_scaler(rows, resolved)
    norm01_row1_full = scale_row_01(rows[0], resolved, scaler)
    norm01_row1 = norm01_row1_full[:n]
    thetas_row1 = [args.angle_scale * x for x in norm01_row1]  # radians

    # Build row-1 circuit and state
    qc_row1 = build_custom_product_circuit(thetas_row1)
    sv_row1 = normalize(Statevector.from_instruction(qc_row1).data)

    # ---- print staged info for row 1 ----
    print("\n=== Custom-Product: Row 1 Demo ===")
    print(f"Normalized (0..1): {[round(v,4) for v in norm01_row1]}")
    print("θ (radians):", np.array(thetas_row1).round(4))
    print("θ (degrees):", (np.array(thetas_row1)*180.0/math.pi).round(2))
    print("\nCircuit:\n", qc_row1.draw(output="text", fold=-1, idle_wires=True).single_string(), sep="")

    # Show statevector (top-K)
    probs = np.abs(sv_row1)**2
    idxs = np.argsort(probs)[::-1][:args.topk]
    print(f"\nTop {len(idxs)} basis states by probability (Qiskit little-endian):")
    for i in idxs:
        ket = "|" + format(i, f"0{n}b") + ">"
        a = sv_row1[i]
        print(f"{ket:>5}  amplitude={a.real:+.6f}{a.imag:+.6f}j   prob={probs[i]:.6f}")

    # Optional bar chart
    labels, top_probs = topk_probs(sv_row1, n, args.topk)
    if args.save:
        save_bar_topk_probs(labels, top_probs, out_path="row1_probs_topk.png")
        print("Saved -> row1_probs_topk.png")

    # ---- expressibility: build many circuits ----
    if args.use_data:
        # use up to S rows; if fewer rows exist, we use all
        S = min(args.samples, len(rows))
        thetas_list = []
        for k in range(S):
            x01 = scale_row_01(rows[k], resolved, scaler)[:n]
            thetas_list.append([args.angle_scale * x for x in x01])
    else:
        # random θ ∈ [0, π]
        thetas_list = [rng.uniform(0.0, math.pi, size=n).tolist() for _ in range(args.samples)]

    circuits = [build_custom_product_circuit(thetas) for thetas in thetas_list]
    expr, fid_list = compute_expressibility(circuits, n_pairs=args.pairs, rng=rng)

    print(f"\nExpressibility (1 - mean fidelity): {expr:.6f}")
    print(f"Fidelity stats: mean={np.mean(fid_list):.6f}, std={np.std(fid_list):.6f}, n={len(fid_list)}")

    # fidelity histogram
    if args.save:
        save_histogram(fid_list, title=f"Fidelity distribution (custom-product, n={n})", out_path="custom_product_fidelity_hist.png")
        print("Saved -> custom_product_fidelity_hist.png")

    print()

if __name__ == "__main__":
    main()
