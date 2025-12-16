# qmlroot/qml/demo_custom_product_express.py
import argparse, csv, math, os
from typing import List

import numpy as np
import matplotlib
matplotlib.use("Agg")  # safe for headless
import matplotlib.pyplot as plt

from qmlroot.qml.feature_maps import build_custom_product_circuitobject
from qmlroot.simulator.simulator import run_circuit
from qmlroot.simulator.metrics_utils import (
    normalize_state, state_fidelity, pairwise_fidelity_sample, expressibility_from_fidelities
)

# ---- CSV helpers (reuse your dataset approach) ----
FEATURE_COLS = [
    "fixed acidity","citric acid","volatile acidity","pH",
    "sulphates","residual sugar","alcohol","density",
]
CANON = {
    "fixed acidity":"fixed acidity","volatile acidity":"volatile acidity",
    "citric acidity":"citric acid","citric acid":"citric acid",
    "ph":"pH","pH":"pH","sulphates":"sulphates",
    "residual sugar":"residual sugar","alcohol":"alcohol","density":"density",
}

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
        vals=[]
        for r in rows:
            v=r.get(c,"")
            if v!="":
                try: vals.append(float(v))
                except: pass
        lo[c],hi[c]=(min(vals),max(vals)) if vals else (0.0,1.0)
    return {c:(lo[c],hi[c]) for c in cols}

def scale_row_01(row, cols, scaler):
    out=[]
    for c in cols:
        try: x=float(row.get(c,0.0))
        except: x=0.0
        lo,hi=scaler[c]
        z=0.0 if hi<=lo else (x-lo)/(hi-lo)
        z=0.0 if z<0 else (1.0 if z>1.0 else z)
        out.append(z)
    return out

def bar_topk_probs(state: np.ndarray, n_qubits: int, K: int, out_path: str):
    probs = np.abs(state)**2
    idxs = np.argsort(probs)[::-1][:K]
    labels = [("|" + format(i, f"0{n_qubits}b") + ">") for i in idxs]
    vals = probs[idxs]
    plt.figure(figsize=(10,4))
    plt.bar(range(len(vals)), vals)
    plt.xticks(range(len(vals)), labels, rotation=45, ha="right")
    plt.ylabel("Probability")
    plt.title(f"Top-{K} basis probabilities")
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()

def hist_fidelity(fids: np.ndarray, title: str, out_path: str):
    plt.figure(figsize=(6,4))
    bins = min(30, max(5, len(np.unique(np.round(fids,3)))))
    plt.hist(fids, bins=bins)
    plt.xlim(-0.05, 1.05)
    plt.xlabel("Fidelity")
    plt.ylabel("Count")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()

def plot_gate_timeline(circ, out_path="circuit_timeline.png"):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 1 + 0.5 * len(circ.qubits)))

    ylabels = [f"q{i}" for i in range(len(circ.qubits))]
    ylocs = np.arange(len(ylabels))
    ax.set_yticks(ylocs)
    ax.set_yticklabels(ylabels)
    ax.set_xlabel("Gate index (sequence order)")

    for t, comp in enumerate(circ.components):
        name = comp.get("type", "")
        tgts = [int(q[1:]) for q in comp.get("qubit_targets", [])]
        for qi in tgts:
            ax.add_patch(plt.Rectangle((t, qi - 0.25), 1, 0.5, color="skyblue", ec="k"))
            ax.text(t + 0.5, qi, name, ha="center", va="center", fontsize=8)

    ax.set_xlim(-0.5, len(circ.components))
    ax.set_ylim(-0.5, len(circ.qubits) - 0.5)
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


# --- ASCII circuit renderer for CircuitObject (sequence-only, not parallel timing) ---
def render_circuit_ascii(circ) -> str:
    # make a line per qubit
    n = len(circ.qubits)
    lines = [f"q{i}: " for i in range(n)]

    def pad(width=7):
        for i in range(n):
            lines[i] += "─" * width

    def angle_str(params):
        # accept either 'theta' or 'phi'
        if not isinstance(params, dict):
            return ""
        if "theta" in params:
            return f"{params['theta']:.4g}"
        if "phi" in params:
            return f"{params['phi']:.4g}"
        return ""

    for comp in circ.components:
        g = comp.get("type", "")
        tgts = comp.get("qubit_targets", [])
        # map "q3" -> 3 etc.
        idxs = []
        for q in tgts:
            try:
                idxs.append(int(q[1:]) if isinstance(q, str) and q.startswith("q") else int(q))
            except Exception:
                pass

        if g in ("RY", "RZ", "RX"):
            theta = angle_str(comp.get("parameters", {}))
            for i in range(n):
                if i in idxs:
                    gate = g + (f"({theta})" if theta != "" else "")
                    lines[i] += f"─{gate}─"
                else:
                    lines[i] += "─" * (len(g) + (len(theta) + 2 if theta else 0) + 2)
        elif g in ("Controlled-NOT", "CNOT", "CX"):
            # identify control/target if present
            ctrl = comp.get("control_qubit", [])
            targ = comp.get("target_qubit", [])
            ctrl_i = int(ctrl[0][1:]) if ctrl and isinstance(ctrl[0], str) and ctrl[0].startswith("q") else (int(ctrl[0]) if ctrl else None)
            targ_i = int(targ[0][1:]) if targ and isinstance(targ[0], str) and targ[0].startswith("q") else (int(targ[0]) if targ else None)
            # fallback to first two targets if control/target not provided
            if ctrl_i is None or targ_i is None:
                if len(idxs) >= 2:
                    ctrl_i, targ_i = idxs[0], idxs[1]
            for i in range(n):
                if i == ctrl_i:
                    lines[i] += "─■─"
                elif i == targ_i:
                    lines[i] += "─X─"
                else:
                    lines[i] += "───"
        elif g == "Measurement":
            for i in range(n):
                if i in idxs:
                    lines[i] += "─M─"
                else:
                    lines[i] += "──"
        else:
            # generic box with gate name
            label = f"[{g}]"
            w = len(label) + 2
            for i in range(n):
                if i in idxs:
                    lines[i] += "─" + label + "─"
                else:
                    lines[i] += "─" * w

        # spacer between ops
        pad(1)

    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser(description="Simulator: custom-product feature map (radians), fidelity, expressibility.")
    ap.add_argument("--csv", required=False, default="data/winequality-red.csv")
    ap.add_argument("--use-data", action="store_true", help="Use dataset rows for expressibility; else random thetas.")
    ap.add_argument("--qubits", type=int, default=8)
    ap.add_argument("--rows", type=int, default=1, help="How many top rows to print (demo).")
    ap.add_argument("--angle-scale", type=float, default=math.pi, help="theta_i = angle_scale * x_i (radians).")
    ap.add_argument("--samples", type=int, default=200, help="#circuits for expressibility")
    ap.add_argument("--pairs", type=int, default=1000, help="#pairwise fidelities sampled")
    ap.add_argument("--topk", type=int, default=16, help="Top-K states for row1 bar chart")
    ap.add_argument("--save", action="store_true", help="Write PNGs (row1_probs_topk.png, custom_fid_hist.png)")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    n = max(1, min(args.qubits, 8))

    # --- load/scale dataset (for demo + optional expressibility) ---
    rows = []
    if args.use_data or args.rows > 0:
        if not os.path.exists(args.csv):
            raise SystemExit(f"CSV not found: {args.csv}")
        rows = load_csv_rows_with_sniff(args.csv)
        if not rows:
            raise SystemExit("No rows in CSV.")
        resolved = resolve_columns(list(rows[0].keys()))
        scaler = build_minmax_scaler(rows, resolved)

    # --- Row demo (first N rows) ---
    demoN = min(args.rows, len(rows)) if rows else 0
    if demoN > 0:
        print(f"\n=== Custom-Product | Row demo: first {demoN} row(s) ===\n")
        for i in range(demoN):
            x01 = scale_row_01(rows[i], resolved, scaler)[:n]
            thetas = [args.angle_scale * z for z in x01]  # radians
            circ = build_custom_product_circuitobject(thetas, name=f"custom_row{i+1}")
            state, clbits, metrics = run_circuit(circ, enable_metrics=True)
            state = normalize_state(state)

            print(f"--- Row {i+1} ---")
            print(f"Normalized (0..1): {[round(v,4) for v in x01]}")
            print("θ (radians):", np.array(thetas).round(4))
            print("θ (degrees):", (np.array(thetas)*180.0/math.pi).round(2))
            print(f"Qubits: {len(circ.qubits)} | Amplitudes: {state.size} | State bytes: {state.nbytes}")
            metrics.summary()

            # print top-K
            probs = np.abs(state)**2
            idxs = np.argsort(probs)[::-1][:args.topk]
            print(f"Top {len(idxs)} basis states (little-endian index):")
            for idx in idxs:
                ket = "|" + format(idx, f"0{n}b") + ">"
                amp = state[idx]
                print(f"{ket:>5}  amplitude={amp.real:+.6f}{amp.imag:+.6f}j  prob={probs[idx]:.6f}")

            if args.save and i == 0:
                bar_topk_probs(state, n, args.topk, out_path="row1_probs_topk.png")
                print("Saved -> row1_probs_topk.png")

    print("\nCircuit (ASCII, sequence order):")
    print(render_circuit_ascii(circ))


    # --- Expressibility set (dataset rows or random thetas) ---
    thetas_list = []
    rng = np.random.default_rng(args.seed)
    if args.use_data:
        S = min(args.samples, len(rows))
        for k in range(S):
            x01 = scale_row_01(rows[k], resolved, scaler)[:n]
            thetas_list.append([args.angle_scale * z for z in x01])
    else:
        # random theta ∈ [0, π]
        thetas_list = [rng.uniform(0.0, math.pi, size=n).tolist() for _ in range(args.samples)]

    # Build circuits and collect states
    states = []
    for tvec in thetas_list:
        c = build_custom_product_circuitobject(tvec, name="custom_expr")
        sv, _, _ = run_circuit(c, enable_metrics=False)
        states.append(normalize_state(sv))
    states = np.stack(states, axis=0)

    # Pairwise fidelities + expressibility
    fids = pairwise_fidelity_sample(states, n_pairs=args.pairs, seed=args.seed)
    expr = expressibility_from_fidelities(fids)
    print(f"\nExpressibility (1 - mean fidelity): {expr:.6f}")
    print(f"Fidelity stats: mean={np.mean(fids):.6f}, std={np.std(fids):.6f}, n={fids.size}")

    if args.save:
        hist_fidelity(fids, title=f"Fidelity distribution (custom-product, n={n})", out_path="custom_fid_hist.png")
        print("Saved -> custom_fid_hist.png\n")

if __name__ == "__main__":
    main()
