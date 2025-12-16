# qmlroot/benchmark/plot_bench.py
import argparse, csv
import matplotlib.pyplot as plt
from collections import defaultdict

def read_rows(csv_path):
    with open(csv_path, newline="") as f:
        r = csv.DictReader(f)
        rows = [dict(x) for x in r]
    # cast common fields
    for rw in rows:
        if rw.get("n", "") not in ("", None):
            rw["n"] = int(rw["n"])
        else:
            rw["n"] = None
        if rw.get("amplitudes", "") not in ("", None):
            rw["amplitudes"] = int(rw["amplitudes"])
        else:
            rw["amplitudes"] = None
        for k in ("state_KB","avg_time_s","std_time_s","rss_after_MB"):
            if rw.get(k, "") not in ("", None):
                rw[k] = float(rw[k])
            else:
                rw[k] = None
    return rows

def group_by_circuit(rows):
    g = defaultdict(list)
    for rw in rows:
        g[rw["circuit"]].append(rw)
    # sort each circuit's rows by n (None last)
    for k in g:
        g[k].sort(key=lambda x: (x["n"] is None, x["n"]))
    return g

def plot_time(groups, out_png):
    plt.figure()
    for circ, rows in groups.items():
        xs = [rw["n"] for rw in rows if rw["n"] is not None]
        ys = [rw["avg_time_s"] for rw in rows if rw["n"] is not None]
        es = [rw["std_time_s"] for rw in rows if rw["n"] is not None]
        if xs and ys:
            plt.errorbar(xs, ys, yerr=es, fmt="o-", capsize=3, label=circ)
        # also plot singletons with no n (rare)
        singles = [rw for rw in rows if rw["n"] is None]
        for rw in singles:
            plt.plot([0], [rw["avg_time_s"]], "o", label=f"{circ} (n=? )")
    plt.title("Average Simulation Time vs Qubits")
    plt.xlabel("Qubits (n)")
    plt.ylabel("Average time (s)")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png, dpi=220)
    plt.close()

def plot_memory(groups, out_png):
    plt.figure()
    for circ, rows in groups.items():
        xs = [rw["n"] for rw in rows if rw["n"] is not None]
        state = [rw["state_KB"] for rw in rows if rw["n"] is not None]
        rss = [rw["rss_after_MB"] for rw in rows if rw["n"] is not None]
        if xs and state:
            plt.plot(xs, state, "o-", label=f"{circ} — state KB")
        if xs and rss:
            plt.plot(xs, rss, "s--", label=f"{circ} — RSS MB")
    plt.title("Memory vs Qubits")
    plt.xlabel("Qubits (n)")
    plt.ylabel("Memory (KB / MB)")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png, dpi=220)
    plt.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="bench_results.csv")
    ap.add_argument("--time-out", default="time_vs_qubits.png")
    ap.add_argument("--mem-out", default="memory_vs_qubits.png")
    args = ap.parse_args()

    rows = read_rows(args.csv)
    groups = group_by_circuit(rows)
    plot_time(groups, args.time_out)
    plot_memory(groups, args.mem_out)
    print(f"Saved: {args.time_out}\nSaved: {args.mem_out}")

if __name__ == "__main__":
    main()
