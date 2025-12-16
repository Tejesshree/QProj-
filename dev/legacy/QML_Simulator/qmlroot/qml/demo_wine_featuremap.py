# qmlroot/qml/demo_wine_featuremap.py
import argparse, math
from typing import List

from qmlroot.qml.datasets import load_csv_rows, build_minmax_scaler, minmax_scale_row
from qmlroot.qml.feature_maps import (build_wine_featuremap_circuit, build_wine_featuremap_custom_product,)
from qmlroot.simulator.simulator import run_circuit

# Column names in typical Wine Quality CSVs:
# Red wine: "fixed acidity","volatile acidity","citric acid","residual sugar","chlorides",
#           "free sulfur dioxide","total sulfur dioxide","density","pH","sulphates","alcohol","quality"
# The user mapping uses "citric acidity" (alias). We support both.
CANON = {
    "fixed acidity": "fixed acidity",
    "volatile acidity": "volatile acidity",
    "citric acidity": "citric acid",  # alias → canonical
    "citric acid": "citric acid",
    "pH": "pH",
    "sulphates": "sulphates",
    "residual sugar": "residual sugar",
    "alcohol": "alcohol",
    "density": "density",
}

WINE_FEATURE_COLUMNS = [
    "fixed acidity",     # q0
    "citric acid",       # q1
    "volatile acidity",  # q2
    "pH",                # q3
    "sulphates",         # q4
    "residual sugar",    # q5
    "alcohol",           # q6
    "density",           # q7
]

def _resolve_columns(sample_row_keys: List[str]) -> List[str]:
    """Map possibly-aliased headers in the CSV to the canonical list above."""
    keys_lower = {k.lower(): k for k in sample_row_keys}
    resolved = []
    for want in WINE_FEATURE_COLUMNS:
        # find a key that matches case-insensitively
        target = None
        for k_canon, k_alias in CANON.items():
            if k_alias == want:
                # search alias in csv keys
                if k_canon.lower() in keys_lower:
                    target = keys_lower[k_canon.lower()]
                    break
        if target is None and want.lower() in keys_lower:
            target = keys_lower[want.lower()]
        if target is None:
            # fallback: keep canonical (will get 0.0)
            target = want
        resolved.append(target)
    return resolved

def main():
    ap = argparse.ArgumentParser(description="Run wine feature map on first N rows and print state vectors.")
    ap.add_argument("--csv", required=True, help="Path to winequality CSV (red or white).")
    ap.add_argument("--rows", type=int, default=5, help="How many top rows to run.")
    ap.add_argument("--angle-scale", type=float, default=math.pi, help="Multiply normalized features by this (radians).")
    ap.add_argument("--rzz-theta", type=float, default=math.pi/4, help="RZZ correlation strength (radians).")
    ap.add_argument(
        "--mode",
        choices=["fixed_rzz", "custom_product"],
        default="fixed_rzz",
        help="Which feature-map circuit to build: "
             "'fixed_rzz' (π/4 RZZ pairs) or 'custom_product' (Qiskit-equivalent product-angle pairs)."
    )
    ap.add_argument("--no-state", action="store_true", help="If set, do not print the full statevector.")
    args = ap.parse_args()   # ← make sure this is here

    # 1) Load dataset
    rows = load_csv_rows(args.csv)
    if not rows:
        print("No rows found in CSV.")
        return

    # 2) Resolve header names
    resolved_cols = _resolve_columns(list(rows[0].keys()))

    # 3) Fit min–max scaler
    scaler = build_minmax_scaler(rows, resolved_cols)

    # 4) Run first N rows
    N = min(args.rows, len(rows))  # ← this now sees 'args'
    print(f"\nRunning Wine Feature Map on first {N} rows (mode={args.mode})\n")

    for i in range(N):
        norm01 = minmax_scale_row(rows[i], resolved_cols, scaler)

        if args.mode == "fixed_rzz":
            circ = build_wine_featuremap_circuit(norm01, angle_scale=args.angle_scale, rzz_theta=args.rzz_theta)
        else:
            angles = [v * args.angle_scale for v in norm01]
            circ = build_wine_featuremap_custom_product(angles)

        state, clbits, metrics = run_circuit(circ, enable_metrics=True)

        print(f"\n--- Row {i+1} ---")
        print(f"Normalized features (first 8): {[round(v,4) for v in norm01[:8]]}")
        print(f"Qubits: {len(circ.qubits)} | Amplitudes: {state.size} | State bytes: {state.nbytes}")
        metrics.summary()
        if not args.no_state:
            print("\nState vector:")
            print(state)

if __name__ == "__main__":
    main()
