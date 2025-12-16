# qmlroot/benchmark/scaling_bench.py
import argparse, csv, importlib, statistics, time, psutil, os, math
from typing import Callable, Optional
from qmlroot.simulator.simulator import run_circuit

# ---------- helpers to reuse your existing code ----------

def _resolve_factory(factory_spec: str) -> Callable:
    """
    Resolve 'package.module:func' into a callable that returns a CircuitObject.
    The factory ideally supports (n, shots). We adapt if it supports fewer args.
    """
    mod_name, func_name = factory_spec.split(":")
    mod = importlib.import_module(mod_name)
    fn = getattr(mod, func_name, None)
    if not callable(fn):
        raise ValueError(f"Factory '{factory_spec}' is not callable")
    return fn

def _resolve_module(module_name: str):
    """
    Load a module expected to export a ready-made 'circuit' (CircuitObject).
    """
    mod = importlib.import_module(module_name)
    if not hasattr(mod, "circuit"):
        raise ValueError(f"Module '{module_name}' does not export 'circuit'")
    return mod

def _call_factory(fn: Callable, n: int, shots: int):
    """Call a factory that may accept (n,shots), (n), or ()."""
    try:
        return fn(n, shots)
    except TypeError:
        try:
            return fn(n)
        except TypeError:
            return fn()

# ---------- KPI extraction from your metrics object ----------

def _safe_attr(obj, *names, default=None, transform=lambda x: x):
    for name in names:
        if hasattr(obj, name):
            try:
                return transform(getattr(obj, name))
            except Exception:
                pass
    return default

def _infer_n_from_circuit(circuit) -> Optional[int]:
    try:
        return len(circuit.qubits)
    except Exception:
        return None

def _infer_n_from_state(state) -> Optional[int]:
    try:
        size = state.size
        n = int(round(math.log2(size)))
        return n if (1 << n) == size else None
    except Exception:
        return None

# ---------- one benchmark run ----------

def bench_once(build_circuit, *, n_for_factory: Optional[int], shots: int):
    """
    build_circuit: callable -> CircuitObject
    n_for_factory: if provided, pass it to factory; ignored in module mode
    """
    circuit = build_circuit(n_for_factory, shots) if n_for_factory is not None else build_circuit()

    t0 = time.perf_counter()
    state, clbits, metrics = run_circuit(circuit, enable_metrics=True)
    wall_s = time.perf_counter() - t0

    # state memory is exact for a given n and dtype
    state_bytes = getattr(state, "nbytes", 0)
    state_kb = state_bytes / 1024.0

    # infer n (prefer circuit, fallback to state size)
    n = _infer_n_from_circuit(circuit)
    if n is None:
        n = _infer_n_from_state(state)

    # process RSS after the run
    rss_after_mb = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

    # try to grab avg/peak RSS from your metrics (supports old/new names)
    avg_rss_mb = _safe_attr(metrics, "avg_rss_mb", "avg_memory", default=None, transform=float)
    peak_rss_mb = _safe_attr(metrics, "peak_rss_mb", "peak_memory", "peak_rss", "peak", default=None, transform=float)

    # gate KPIs
    total_gates = _safe_attr(metrics, "gate_count", default=None, transform=int)
    gate_times = _safe_attr(metrics, "gate_times", default={})
    per_gate_avg = {}
    try:
        for g, ts in gate_times.items():
            if ts:
                per_gate_avg[g] = sum(ts)/len(ts)
    except Exception:
        pass

    return {
        "n": n,
        "amplitudes": (2**n if n is not None else ""),
        "state_kb": state_kb,
        "state_bytes": state_bytes,
        "wall_s": wall_s,
        "rss_after_mb": rss_after_mb,
        "avg_rss_mb": avg_rss_mb,
        "peak_rss_mb": peak_rss_mb,
        "total_gates": total_gates,
        "per_gate_avg": per_gate_avg,
    }

# ---------- main CLI ----------

def main():
    ap = argparse.ArgumentParser(description="Generic scaling benchmark using existing repo circuits.")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--factory", help="Parametric builder: package.module:func  (expects func(n, shots) ideally)")
    mode.add_argument("--module", help="Fixed circuit module exporting 'circuit': package.module")

    ap.add_argument("--circuit-name", default="", help="Label to include in CSV (optional).")
    ap.add_argument("--n-min", type=int, default=2, help="Min qubits (factory mode).")
    ap.add_argument("--n-max", type=int, default=12, help="Max qubits (factory mode).")
    ap.add_argument("--iters", type=int, default=5, help="Iterations per n.")
    ap.add_argument("--shots", type=int, default=2000, help="Shots for measurement components.")
    ap.add_argument("--csv", type=str, default="bench_results.csv")
    args = ap.parse_args()

    rows = []
    print(" n | amplitudes | state_KB |  avg_time_s  |  std_time_s  | rss_after_MB | avg_RSS_MB | peak_RSS_MB | total_gates")
    print("-" * 110)

    if args.factory:
        make_fn = _resolve_factory(args.factory)

        def build(n, shots):
            return _call_factory(make_fn, n, shots)

        for n in range(args.n_min, args.n_max + 1):
            times, rss_after, avg_rss, peak_rss = [], [], [], []
            state_kb = None
            total_gates = None
            per_gate_accum = {}

            for i in range(args.iters):
                out = bench_once(build, n_for_factory=n, shots=args.shots)
                times.append(out["wall_s"])
                rss_after.append(out["rss_after_mb"])
                if out["avg_rss_mb"] is not None:
                    avg_rss.append(out["avg_rss_mb"])
                if out["peak_rss_mb"] is not None:
                    peak_rss.append(out["peak_rss_mb"])
                if state_kb is None:
                    state_kb = out["state_kb"]
                if total_gates is None and out["total_gates"] is not None:
                    total_gates = out["total_gates"]
                # collect per-gate avgs to summarize later (mean over iterations)
                for g, val in out["per_gate_avg"].items():
                    per_gate_accum.setdefault(g, []).append(val)

            row = {
                "circuit": args.circuit_name or args.factory,
                "n": n,
                "amplitudes": 2**n,
                "state_KB": round(state_kb, 3),
                "state_bytes": int(state_kb * 1024),
                "avg_time_s": round(statistics.mean(times), 6),
                "std_time_s": round(statistics.stdev(times), 6) if len(times) > 1 else 0.0,
                "rss_after_MB": round(statistics.mean(rss_after), 2),
                "avg_RSS_MB": round(statistics.mean(avg_rss), 2) if avg_rss else "",
                "peak_RSS_MB": round(statistics.mean(peak_rss), 2) if peak_rss else "",
                "total_gates": total_gates if total_gates is not None else "",
            }

            # flatten per-gate averages into columns like gate_H_avg_s, gate_CX_avg_s, etc.
            for g, vals in per_gate_accum.items():
                safe = g.replace(" ", "_").replace("-", "_")
                row[f"gate_{safe}_avg_s"] = round(statistics.mean(vals), 6)

            rows.append(row)
            print(f"{row['n']:2d} | {row['amplitudes']:10d} | {row['state_KB']:9.3f} | "
                  f"{row['avg_time_s']:11.6f} | {row['std_time_s']:11.6f} | "
                  f"{row['rss_after_MB']:12.2f} | {row['avg_RSS_MB']:10} | {row['peak_RSS_MB']:11} | {row['total_gates']}")

    else:
        # MODULE mode: run a single ready-made circuit for --iters iterations
        mod = _resolve_module(args.module)

        def build_fixed(_n_unused, _shots_unused):
            return mod.circuit

        results = [bench_once(build_fixed, n_for_factory=None, shots=args.shots) for _ in range(args.iters)]
        times = [r["wall_s"] for r in results]
        state_kb = results[0]["state_kb"]
        n = results[0]["n"]
        amps = results[0]["amplitudes"] if results[0]["amplitudes"] != "" else (2**n if n is not None else "")
        rss_after = [r["rss_after_mb"] for r in results]
        avg_rss = [r["avg_rss_mb"] for r in results if r["avg_rss_mb"] is not None]
        peak_rss = [r["peak_rss_mb"] for r in results if r["peak_rss_mb"] is not None]
        total_gates = results[0]["total_gates"]

        # merge per-gate averages across iterations
        per_gate_accum = {}
        for r in results:
            for g, v in r["per_gate_avg"].items():
                per_gate_accum.setdefault(g, []).append(v)

        row = {
            "circuit": args.circuit_name or args.module,
            "n": n if n is not None else "",
            "amplitudes": amps,
            "state_KB": round(state_kb, 3),
            "state_bytes": int(state_kb * 1024),
            "avg_time_s": round(statistics.mean(times), 6),
            "std_time_s": round(statistics.stdev(times), 6) if len(times) > 1 else 0.0,
            "rss_after_MB": round(statistics.mean(rss_after), 2),
            "avg_RSS_MB": round(statistics.mean(avg_rss), 2) if avg_rss else "",
            "peak_RSS_MB": round(statistics.mean(peak_rss), 2) if peak_rss else "",
            "total_gates": total_gates if total_gates is not None else "",
        }
        for g, vals in per_gate_accum.items():
            safe = g.replace(" ", "_").replace("-", "_")
            row[f"gate_{safe}_avg_s"] = round(statistics.mean(vals), 6)

        rows.append(row)
        print(f"{row['n']:2} | {row['amplitudes']:10} | {row['state_KB']:9.3f} | "
              f"{row['avg_time_s']:11.6f} | {row['std_time_s']:11.6f} | "
              f"{row['rss_after_MB']:12.2f} | {row['avg_RSS_MB']:10} | {row['peak_RSS_MB']:11} | {row['total_gates']}")

    # Write CSV
    if rows:
        with open(args.csv, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nSaved: {args.csv}")

if __name__ == "__main__":
    main()
