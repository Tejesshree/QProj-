# app/qml_adapter.py

import os
import time
from typing import Dict, Any, Literal, Tuple, List, Optional

import numpy as np

# ---- Core CircuitObject & simulator ----
from CircuitObject import CircuitObject
from simulator.simulator import run_circuit

# ---- CSV Handler ----
from app.csv_handler import load_and_preprocess

# ---- Feature maps ----
from qml.qmlcir.feature_maps import (
    build_feature_map_ry,
    build_feature_map_z,
    build_feature_map_zz,
    build_feature_map_pauli,
    build_feature_map_angle,
)

# ---- Ansatz / binding / dataset runner ----
from qml.qmlcir.ansatz_builders import (
    append_ansatz_hwe,
    append_ansatz_real_amp,
    append_ansatz_twolocal,
)
from qml.qmlcir.binding import build_full_model_circuit
from qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qml.qmlcir.text_circuit_drawer import draw_ascii_circuit

# ---- Training ----
from qml.optimizer.training_loop import (
    train_vqa_model,
    make_cost_fn,
)
from qml.optimizer.spsa_optimizer import spsa_step

# ---- Optimizers ----
from app.optimizers import (
    AdamOptimizer,
    RMSPropOptimizer,
    SPSAOptimizer,
    FiniteDifferenceOptimizer,
)

# ---- Metrics ----
from qml.metrics.metrics import evaluate_binary_classification

# ---- Plots ----
from qml.visuals.plot_utils import plot_loss_curve
from qml.visuals.confusion_plot import plot_confusion
from qml.visuals.decision_boundary import plot_decision_boundary


# -------------------------------------------------------------------
#  Helpers: dataset, circuit, training & sim summaries
# -------------------------------------------------------------------

def summarize_dataset(X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
    """Basic dataset summary for dashboard."""
    n_samples = int(X.shape[0])
    n_features = int(X.shape[1]) if X.ndim > 1 else 1

    unique, counts = np.unique(y, return_counts=True)
    class_counts = {int(k): int(v) for k, v in zip(unique, counts)}

    return {
        "n_samples": n_samples,
        "n_features": n_features,
        "class_counts": class_counts,
    }


def compute_circuit_stats(circuit: CircuitObject) -> Dict[str, Any]:
    """
    Compute simple structural statistics of a CircuitObject:
    - total gates
    - counts by type
    - #parameters
    - approximate depth (greedy parallel layering)
    - #two-qubit gates
    - #qubits   <-- NEW
    """
    components = getattr(circuit, "components", []) or []
    qubits = getattr(circuit, "qubits", []) or []

    num_gates = 0
    gate_counts: Dict[str, int] = {}
    num_parameters = 0
    two_qubit_gates = 0

    # Map id -> index for qubits
    qid_to_index = {q["id"]: q["index"] for q in qubits}

    # Greedy layering for approximate depth
    layers: List[set] = []

    for op in components:
        g_type = op.get("type")
        if g_type is None:
            continue

        # Count gate
        num_gates += 1
        gate_counts[g_type] = gate_counts.get(g_type, 0) + 1

        # Parameters
        params = op.get("parameters") or {}
        if isinstance(params, dict) and len(params) > 0:
            num_parameters += len(params)

        # Qubits touched by this op
        targets = op.get("qubit_targets") or []
        touched = {qid_to_index[t] for t in targets if t in qid_to_index}

        if len(touched) == 2 and g_type not in ("Measurement",):
            two_qubit_gates += 1

        # Depth layering
        if not touched:
            continue
        placed = False
        for layer in layers:
            if layer.isdisjoint(touched):
                layer.update(touched)
                placed = True
                break
        if not placed:
            layers.append(set(touched))

    depth = len(layers)

    return {
        "num_gates": int(num_gates),
        "gate_counts": {str(k): int(v) for k, v in gate_counts.items()},
        "num_parameters": int(num_parameters),
        "depth": int(depth),
        "two_qubit_gates": int(two_qubit_gates),
        "num_qubits": int(len(qubits)),   # 🔥 NEW LINE
    }



def state_to_serializable(state: np.ndarray) -> List[Dict[str, float]]:
    """
    Convert complex statevector into JSON-friendly list of {re, im}.
    """
    out: List[Dict[str, float]] = []
    for amp in state:
        out.append({
            "re": float(np.real(amp)),
            "im": float(np.imag(amp)),
        })
    return out


def summarize_training(loss_history: List[float]) -> Dict[str, Any]:
    """Basic training summary from loss history."""
    if not loss_history:
        return {
            "n_epochs": 0,
            "initial_loss": None,
            "final_loss": None,
            "best_loss": None,
        }

    initial_loss = float(loss_history[0])
    final_loss = float(loss_history[-1])
    best_loss = float(min(loss_history))

    return {
        "n_epochs": int(len(loss_history)),
        "initial_loss": initial_loss,
        "final_loss": final_loss,
        "best_loss": best_loss,
    }


def _to_float_or_list(v: Any) -> Any:
    """
    Helper to safely convert gate_times-like structures to JSON-safe values.
    - scalar → float
    - list/tuple/np.ndarray → list of float
    - otherwise → string
    """
    if isinstance(v, (int, float, np.number)):
        return float(v)
    if isinstance(v, (list, tuple, np.ndarray)):
        return [float(x) for x in v]
    return str(v)


def summarize_simulation_metrics(sim_metrics: Any) -> Dict[str, Any]:
    """
    Convert SimulationMetrics object to a JSON-friendly dict.
    Robustly compute:
      - total_gates: from sim_metrics.total_gates OR sum(gate_counts)
      - total_time: from sim_metrics.total_time OR (end_time - start_time)
                    OR sum of gate_times if provided
    """
    if sim_metrics is None:
        return {}

    # Get fields (use getattr so we don't crash if not present)
    gate_counts = getattr(sim_metrics, "gate_counts", {}) or {}
    gate_times = getattr(sim_metrics, "gate_times", {}) or {}
    total_gates_attr = getattr(sim_metrics, "total_gates", None)

    avg_memory = getattr(sim_metrics, "avg_memory", None)
    max_memory = getattr(sim_metrics, "max_memory", None)
    total_time_attr = getattr(sim_metrics, "total_time", None)

    start_time = getattr(sim_metrics, "start_time", None)
    end_time = getattr(sim_metrics, "end_time", None)

    # Memory usage fallback (some implementations use memory_usage)
    mem_usage = getattr(sim_metrics, "memory_usage", None)

    # --- Compute total_gates robustly ---
    total_gates = None
    try:
        if total_gates_attr is not None:
            total_gates = int(total_gates_attr)
        else:
            # sum numeric values in gate_counts (handle dict values being numeric or lists)
            s = 0
            for v in (gate_counts or {}).values():
                if isinstance(v, (list, tuple)):
                    # maybe gate_counts stores a list per gate — sum lengths
                    try:
                        s += sum(int(x) for x in v)
                    except Exception:
                        # fallback: add length
                        s += len(v)
                else:
                    try:
                        s += int(v)
                    except Exception:
                        pass
            total_gates = int(s) if s > 0 else None
    except Exception:
        total_gates = None

    # --- Compute total_time robustly ---
    total_time = None
    try:
        if total_time_attr is not None:
            total_time = float(total_time_attr)
        elif start_time is not None and end_time is not None:
            # assume these are numeric timestamps or datetimes that support subtraction
            try:
                total_time = float(end_time - start_time)
            except Exception:
                # maybe datetimes: get total_seconds
                try:
                    total_time = float((end_time - start_time).total_seconds())
                except Exception:
                    total_time = None
        else:
            # fallback: sum gate_times values if they represent durations
            # gate_times could be like {'H': 0.001, 'CNOT': 0.002} or {'H': [0.001, 0.001]}
            s = 0.0
            has_any = False
            for v in (gate_times or {}).values():
                if isinstance(v, (list, tuple, np.ndarray)):
                    try:
                        s += sum(float(x) for x in v)
                        has_any = True
                    except Exception:
                        # ignore non-numeric entries
                        pass
                else:
                    try:
                        s += float(v)
                        has_any = True
                    except Exception:
                        pass
            if has_any:
                total_time = float(s) if s > 0 else None
    except Exception:
        total_time = None

    # --- Convert gate_counts & gate_times to pure Python types for JSON ---
    gate_counts_py = {str(k): int(v) if not isinstance(v, (list, tuple, np.ndarray)) else _to_float_or_list(v)
                      for k, v in (gate_counts or {}).items()}
    gate_times_py = {str(k): _to_float_or_list(v) for k, v in (gate_times or {}).items()}

    # Memory samples -> list of floats if provided
    if mem_usage is not None:
        if isinstance(mem_usage, (list, tuple, np.ndarray)):
            mem_usage_py = [float(x) for x in mem_usage]
        else:
            mem_usage_py = [float(mem_usage)]
    else:
        mem_usage_py = None

    # Additional fallbacks for total_gates when simulator doesn't provide it
    try:
        if total_gates in (None, 0):
            # Fallback 1: if sim_metrics has a 'gates' list
            gates_list = getattr(sim_metrics, "gates", None)
            if gates_list is not None:
                try:
                    total_gates = int(len(gates_list))
                except Exception:
                    pass

        if total_gates in (None, 0):
            # Fallback 2: if sim_metrics contains a circuit object with components
            circ = getattr(sim_metrics, "circuit", None)
            if circ is not None:
                comps = getattr(circ, "components", None)
                if comps is not None:
                    try:
                        total_gates = int(len(comps))
                    except Exception:
                        pass
    except Exception:
        # keep whatever total_gates we have
        pass

    # Debugging aid: print sim_metrics shape/content so we can see which fields exist
    try:
        print("=== SIM METRICS DEBUG ===")
        print(sim_metrics)
        print("DIR:", dir(sim_metrics))
        try:
            print("VARS:", vars(sim_metrics))
        except Exception:
            print("VARS: <unavailable>")
        print("==========================")
    except Exception:
        # Avoid breaking summarization if printing fails
        pass

    return {
        "gate_counts": gate_counts_py,
        "gate_times": gate_times_py,
        # Always return an int for total_gates so the frontend can display 0 if unknown
        "total_gates": int(total_gates) if total_gates is not None else 0,
        "avg_memory": float(avg_memory) if avg_memory is not None else None,
        "max_memory": float(max_memory) if max_memory is not None else None,
        "total_time": float(total_time) if total_time is not None else None,
        "memory_samples": mem_usage_py,
    }


# -------------------------------------------------------------------
# 1) DATASET LOADING
# -------------------------------------------------------------------

def load_dataset(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generic dataset loader for the UI.

    config["source"]:
        - "csv":      user-uploaded CSV
        - "unsw_v2":  UNSW-NB15 via dataset_sampler_unsw_v2
        - "xor":      built-in XOR toy dataset
        - "iris":     built-in Iris binary subset

    Returns a dict with at least:
        {
          "X": np.ndarray or list,
          "y": np.ndarray or list,
          # optionally X_train, X_test, ...
        }
    """
    source = config.get("source", "csv")

    if source == "xor":
        X = np.array([[0, 0],
                      [0, 1],
                      [1, 0],
                      [1, 1]], dtype=float)
        y = np.array([0, 1, 1, 0], dtype=int)
        return {"X": X, "y": y}

    if source == "iris":
        from sklearn.datasets import load_iris
        from sklearn.preprocessing import StandardScaler
        from sklearn.model_selection import train_test_split

        data = load_iris()
        X = data.data
        y = data.target

        # Example: make it binary (class 0 vs non-0)
        y_bin = (y != 0).astype(int)

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_bin, test_size=0.3, random_state=42, stratify=y_bin
        )

        return {
            "X_train": X_train,
            "y_train": y_train,
            "X_test": X_test,
            "y_test": y_test,
            "scaler": scaler,
        }

    if source == "unsw_v2":
        csv_path = config.get("csv_path")
        if not csv_path:
            raise ValueError("unsw_v2 source requires csv_path")
        # Import here to avoid circular deps
        from qml.data.dataset_sampler_unsw_v2 import load_unsw_v2
        return load_unsw_v2(csv_path)

    # Generic CSV with manual column selection
    if source == "csv":
        csv_path = config.get("csv_path")
        csv_filename = config.get("csv_filename")
        feature_columns = config.get("feature_columns", [])
        label_column = config.get("label_column")
        preprocessing = config.get("preprocessing")
        
        # Debug logging
        print(f"[CSV LOADER] csv_path={csv_path}, csv_filename={csv_filename}")
        
        # Resolve path: support both temp files and data folder
        if csv_path:
            # csv_path can be absolute (temp) or relative (data folder)
            from pathlib import Path
            path_obj = Path(csv_path)
            
            # If absolute path, use as-is
            if path_obj.is_absolute():
                resolved_path = str(path_obj)
                print(f"[CSV LOADER] Using absolute path: {resolved_path}")
            else:
                # Relative path - resolve from data folder
                data_folder = Path(__file__).parent.parent / "data"
                resolved_path = str(data_folder / csv_path)
                print(f"[CSV LOADER] Using data folder path: {resolved_path}")
        elif csv_filename:
            # Legacy: only filename provided, resolve from data folder
            from pathlib import Path
            data_folder = Path(__file__).parent.parent / "data"
            resolved_path = str(data_folder / csv_filename)
            print(f"[CSV LOADER] Using data folder (legacy filename): {resolved_path}")
        else:
            raise ValueError(
                "CSV source requires csv_path or csv_filename"
            )
        
        if not feature_columns or not label_column:
            raise ValueError(
                "CSV source requires feature_columns and label_column"
            )
        
        # Validate path exists
        from pathlib import Path
        if not Path(resolved_path).exists():
            raise ValueError(f"CSV file not found: {resolved_path}")
        
        print(f"[CSV LOADER] Loading CSV from: {resolved_path}")
        
        # Use new CSV handler
        result = load_and_preprocess(
            csv_path=resolved_path,
            feature_columns=feature_columns,
            label_column=label_column,
            preprocessing=preprocessing,
        )
        return result

    raise ValueError(f"Unknown dataset source: {source}")


# -------------------------------------------------------------------
# 2) FEATURE MAP BUILDER
# -------------------------------------------------------------------

def build_feature_map(
    features: np.ndarray,
    fm_type: Literal["ry_feature_map", "z_feature_map", "zz_feature_map", "pauli_feature_map", "angle_feature_map"],
    scale: float = np.pi,
    entanglement: str = "linear",
) -> CircuitObject:
    """
    Build a pure feature-map CircuitObject from a single feature vector.
    """
    n_qubits = len(features)
    config = {
        "n_qubits": n_qubits,
        "data": features,
        "scale": scale,
        "entanglement": entanglement,
    }

    if fm_type == "ry_feature_map":
        return build_feature_map_ry(config)
    if fm_type == "z_feature_map":
        return build_feature_map_z(config)
    if fm_type == "zz_feature_map":
        return build_feature_map_zz(config)
    if fm_type == "pauli_feature_map":
        return build_feature_map_pauli(config)
    if fm_type == "angle_feature_map":
        # allow rotation and optional n_qubits to be supplied in config
        return build_feature_map_angle(config)

    raise ValueError(f"Unsupported feature map type: {fm_type}")


# -------------------------------------------------------------------
# 3) ANSATZ BUILDER
# -------------------------------------------------------------------

def build_ansatz(
    base_circuit: CircuitObject,
    ansatz_type: Literal["hea_ansatz", "real_amp_ansatz", "twolocal_ansatz"],
    n_layers: int,
    params: Optional[Dict[str, float]] = None,
    ansatz_config: Optional[Dict[str, Any]] = None,
) -> Tuple[CircuitObject, Dict[str, float]]:
    """
    Append ansatz layers to an existing circuit.
    Returns (circuit, params_dict).
    
    For twolocal_ansatz, ansatz_config should include:
      - rotation_gates: str or list of rotation gate names
      - entanglement_gate: 'CX', 'CZ', 'CRX'
      - entanglement_pattern: 'linear', 'circular', 'pairwise', 'full', 'none'
    """
    if ansatz_type == "hea_ansatz":
        return append_ansatz_hwe(base_circuit, n_layers, params=params)
    if ansatz_type == "real_amp_ansatz":
        return append_ansatz_real_amp(base_circuit, n_layers, params=params)
    if ansatz_type == "twolocal_ansatz":
        if ansatz_config is None:
            ansatz_config = {}
        return append_ansatz_twolocal(
            base_circuit,
            n_layers=n_layers,
            rotation_gates=ansatz_config.get("rotation_gates", "RY"),
            entanglement_gate=ansatz_config.get("entanglement_gate", "CX"),
            entanglement_pattern=ansatz_config.get("entanglement_pattern", "linear"),
            params=params
        )
    raise ValueError(f"Unsupported ansatz type: {ansatz_type}")


# -------------------------------------------------------------------
# 4) TRAINING LOOP + METRIC ENRICHMENT
# -------------------------------------------------------------------

def run_training_loop(
    X: np.ndarray | list,
    y: np.ndarray | list,
    fm_type: str,
    ansatz_type: str,
    n_layers: int = 2,
    method: Literal["finite_diff", "spsa", "adam", "rmsprop"] = "finite_diff",
    n_epochs: int = 20,
    lr: float = 0.1,
    eps: float = 1e-2,
    beta1: float = 0.9,
    beta2: float = 0.999,
    beta: float = 0.9,
    init_params: Optional[Dict[str, float]] = None,
    verbose: bool = True,
    fm_entanglement: str = "linear",
    ansatz_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    High-level training driver + rich metrics.

    Returns dict containing (at least):
      - "final_params"
      - "loss_history"
      - "preds_prob1"
      - "labels"
      - "fm_type", "ansatz_type", "n_layers"
      - "dataset_summary"
      - "training_summary"
      - "simulation_summary"
      - "circuit_ascii"
      - "circuit_qasm3"
      - "circuit_stats"
      - "statevector"
    """
    # Ensure numpy arrays for internal processing
    X = np.array(X)
    y = np.array(y)

    dataset_summary = summarize_dataset(X, y)

    # -----------------------------
    # Training
    # -----------------------------
    if method == "finite_diff":
        # Use built-in training loop
        raw_result = train_vqa_model(
            X=X.tolist(),
            y=y.tolist(),
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            init_params=init_params,
            n_epochs=n_epochs,
            lr=lr,
            eps=eps,
            verbose=verbose,
        )
        # one more forward pass to get predictions
        fwd = run_dataset_forward_pass(
            X=X.tolist(),
            y=y.tolist(),
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            ansatz_params=raw_result["final_params"],
            visualize_first_sample=False,
        )
        preds_prob1 = fwd["preds_prob1"]
        labels = fwd["labels"]

        loss_history = raw_result.get("loss_history", [])

        final_params = raw_result.get("final_params", {})

    elif method == "spsa":
        # Warm-start params properly to avoid KeyError 'RY_L0_Q0'
        if init_params is None:
            warm = run_dataset_forward_pass(
                X=X.tolist(),
                y=y.tolist(),
                fm_type=fm_type,
                ansatz_type=ansatz_type,
                n_layers=n_layers,
                ansatz_params=None,
                fm_entanglement=fm_entanglement,
                visualize_first_sample=False,
            )
            params = warm.get("ansatz_params_out", {}) or {}
        else:
            params = dict(init_params)

        cost_fn = make_cost_fn(
            X.tolist(),
            y.tolist(),
            fm_type,
            ansatz_type,
            n_layers,
            fm_entanglement,
        )

        losses: List[float] = []
        for epoch in range(n_epochs):
            params, loss_p, loss_m = spsa_step(
                params,
                cost_fn,
                alpha=lr,
                epsilon=eps,
            )
            loss = float((loss_p + loss_m) / 2.0)
            losses.append(loss)
            if verbose:
                print(f"[SPSA Epoch {epoch:02d}] Loss={loss:.4f}")

        fwd = run_dataset_forward_pass(
            X=X.tolist(),
            y=y.tolist(),
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            ansatz_params=params,
            visualize_first_sample=False,
            fm_entanglement=fm_entanglement,
        )
        preds_prob1 = fwd["preds_prob1"]
        labels = fwd["labels"]
        loss_history = losses
        final_params = params

    elif method in ("adam", "rmsprop"):
        # Warm-start params properly to avoid KeyError 'RY_L0_Q0'
        if init_params is None:
            warm = run_dataset_forward_pass(
                X=X.tolist(),
                y=y.tolist(),
                fm_type=fm_type,
                ansatz_type=ansatz_type,
                n_layers=n_layers,
                ansatz_params=None,
                fm_entanglement=fm_entanglement,
                visualize_first_sample=False,
            )
            params = warm.get("ansatz_params_out", {}) or {}
        else:
            params = dict(init_params)

        cost_fn = make_cost_fn(
            X.tolist(),
            y.tolist(),
            fm_type,
            ansatz_type,
            n_layers,
            fm_entanglement,
        )

        losses: List[float] = []
        
        # Instantiate appropriate optimizer
        if method == "adam":
            optimizer = AdamOptimizer(lr=lr, beta1=beta1, beta2=beta2, eps=eps)
        elif method == "rmsprop":
            optimizer = RMSPropOptimizer(lr=lr, beta=beta, eps=eps)

        for epoch in range(n_epochs):
            # Compute finite difference gradients
            grads = {}
            delta = eps
            for key in params:
                params_plus = dict(params)
                params_plus[key] += delta
                loss_plus = cost_fn(params_plus)
                
                params_minus = dict(params)
                params_minus[key] -= delta
                loss_minus = cost_fn(params_minus)
                
                grads[key] = (loss_plus - loss_minus) / (2.0 * delta)
            
            # Apply optimizer step
            params = optimizer.step(params, grads)
            
            # Compute current loss for logging
            loss = float(cost_fn(params))
            
            losses.append(loss)
            if verbose:
                print(f"[{method.upper()} Epoch {epoch:02d}] Loss={loss:.4f}")

        fwd = run_dataset_forward_pass(
            X=X.tolist(),
            y=y.tolist(),
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            ansatz_params=params,
            visualize_first_sample=False,
            fm_entanglement=fm_entanglement,
        )
        preds_prob1 = fwd["preds_prob1"]
        labels = fwd["labels"]
        loss_history = losses
        final_params = params

    else:
        raise ValueError(f"Unknown training method: {method}")

    # Ensure python-native loss history
    loss_history_py = [float(v) for v in loss_history]
    training_summary = summarize_training(loss_history_py)

    # -----------------------------
    # Sample circuit + simulation metrics
    # -----------------------------
    sim_summary: Dict[str, Any] = {}
    ascii_circ: Optional[str] = None
    qasm3: Optional[str] = None
    circuit_stats: Optional[Dict[str, Any]] = None
    state_serializable: Optional[List[Dict[str, float]]] = None

    if X.shape[0] > 0:
        sample_x = X[0].tolist()
        sample_y = int(y[0])  # not used yet, but kept for completeness

        fm_config = {
            "type": fm_type,
            "n_qubits": len(sample_x),
            "data": sample_x,
        }
        # Build ansatz_config for circuit construction
        local_ansatz_config = {
            "type": ansatz_type,
            "n_layers": n_layers,
        }
        
        # Add TwoLocal-specific config if present
        if ansatz_config is not None:
            if "rotation_gates" in ansatz_config and ansatz_config["rotation_gates"]:
                local_ansatz_config["rotation_gates"] = ansatz_config["rotation_gates"]
            if "entanglement_gate" in ansatz_config and ansatz_config["entanglement_gate"]:
                local_ansatz_config["entanglement_gate"] = ansatz_config["entanglement_gate"]
            if "entanglement_pattern" in ansatz_config and ansatz_config["entanglement_pattern"]:
                local_ansatz_config["entanglement_pattern"] = ansatz_config["entanglement_pattern"]

        # Build circuit with final params
        circuit, used_params = build_full_model_circuit(
            sample_config=fm_config,
            ansatz_config=local_ansatz_config,
            ansatz_params=final_params,
            show_parts=False,
        )


        # Run simulator with metrics
        state, clbits, sim_metrics = run_circuit(circuit, enable_metrics=True)

        circuit_stats = compute_circuit_stats(circuit)
        ascii_circ = draw_ascii_circuit(circuit)

        # QASM3 export might fail if transpiler not set up; catch gracefully
        try:
            qasm3 = circuit.toQASM3()
        except Exception:
            qasm3 = None

        sim_summary = summarize_simulation_metrics(sim_metrics)
        # If simulator did not provide total_gates, fall back to circuit_stats (reliable)
        try:
            if sim_summary.get("total_gates", 0) in (0, None):
                if circuit_stats and isinstance(circuit_stats, dict):
                    if "num_gates" in circuit_stats and circuit_stats["num_gates"]:
                        sim_summary["total_gates"] = int(circuit_stats["num_gates"])
                    elif "gate_counts" in circuit_stats and circuit_stats["gate_counts"]:
                        try:
                            sim_summary["total_gates"] = int(sum(int(v) for v in circuit_stats["gate_counts"].values()))
                        except Exception:
                            # best-effort: leave as-is
                            pass
        except Exception:
            # don't let fallback break the pipeline
            pass
        state_serializable = state_to_serializable(state)

    # -----------------------------
    # Prepare FINAL JSON-SAFE RESULT
    # -----------------------------

    labels_py = [int(v) for v in labels]
    preds_prob1_py = [float(v) for v in preds_prob1]

    # Convert params to python-native floats
    final_params_py = {
        str(k): float(v) for k, v in (final_params or {}).items()
    }

    result: Dict[str, Any] = {
        # Core training outputs
        "final_params": final_params_py,
        "loss_history": loss_history_py,
        "preds_prob1": preds_prob1_py,
        "labels": labels_py,

        # Config
        "fm_type": str(fm_type),
        "ansatz_type": str(ansatz_type),
        "n_layers": int(n_layers),

        # Dataset & training summaries
        "dataset_summary": dataset_summary,
        "training_summary": training_summary,

        # Simulation / circuit info
        "simulation_summary": sim_summary,
        "circuit_stats": circuit_stats,
        "circuit_ascii": ascii_circ,
        "circuit_qasm3": qasm3,
        "statevector": state_serializable,

        # Optional raw data: keep as python lists
        "X": X.tolist(),
        "y": y.tolist(),
    }

    # -----------------------------
    # FINAL RETURN (single unified result dict)
    # -----------------------------
    result.update({
        "performance": sim_summary,
        "simulator_metrics": sim_summary,
        "circuit_summary": circuit_stats,
        "state_summary": state_serializable,
    })

    return result




# -------------------------------------------------------------------
# 5) METRICS
# -------------------------------------------------------------------

def compute_metrics(
    y_true,
    y_pred_probs,
    threshold: float = 0.5,
) -> Dict[str, Any]:
    """
    Robust metric computation for binary classification.

    Policy:
      - Validate inputs (y_true must be binary 0/1)
      - Compute confusion-matrix robustly (accept ndarray or list-of-lists)
      - Compute precision/recall/f1 strictly from confusion matrix (canonical source)
      - Normalize NaN/inf -> 0.0
    """
    import math

    def _safe_num(x, default=0.0):
        try:
            fx = float(x)
            if math.isnan(fx) or math.isinf(fx):
                return default
            return fx
        except Exception:
            return default

    def _cm_to_ints(cm):
        # Accept numpy arrays shape (2,2) or list-of-lists [[tn,fp],[fn,tp]]
        if isinstance(cm, np.ndarray):
            if cm.shape == (2, 2):
                tn, fp = int(round(cm[0, 0])), int(round(cm[0, 1]))
                fn, tp = int(round(cm[1, 0])), int(round(cm[1, 1]))
                return tn, fp, fn, tp
            raise ValueError("confusion_matrix ndarray must have shape (2,2)")
        if isinstance(cm, (list, tuple)) and len(cm) == 2:
            r0, r1 = cm[0], cm[1]
            if isinstance(r0, (list, tuple, np.ndarray)) and isinstance(r1, (list, tuple, np.ndarray)):
                if len(r0) == 2 and len(r1) == 2:
                    tn, fp = int(round(float(r0[0]))), int(round(float(r0[1])))
                    fn, tp = int(round(float(r1[0]))), int(round(float(r1[1])))
                    return tn, fp, fn, tp
        raise ValueError("confusion_matrix must be 2x2 list or ndarray")

    y_true_np = np.asarray(y_true)
    y_pred_np = np.asarray(y_pred_probs, dtype=float)

    if y_true_np.shape[0] != y_pred_np.shape[0]:
        raise ValueError("y_true and y_pred_probs must have same length")

    uniques = np.unique(y_true_np)
    if not set(uniques.tolist()).issubset({0, 1, True, False}):
        raise ValueError(f"compute_metrics expects binary labels 0/1; got {uniques}")

    # Clip probabilities to [0,1]; prefer clipping with warning over silent nonsense
    if np.any(y_pred_np < 0.0) or np.any(y_pred_np > 1.0):
        y_pred_np = np.clip(y_pred_np, 0.0, 1.0)

    # Try to use existing evaluator to get confusion matrix & accuracy
    m = evaluate_binary_classification(y_true_np, y_pred_np, threshold=threshold)

    cm = m.get("confusion_matrix", None) if isinstance(m, dict) else None
    if cm is None:
        # fallback: compute from thresholded preds
        preds = (y_pred_np >= threshold).astype(int)
        tn = int(np.sum((preds == 0) & (y_true_np == 0)))
        fp = int(np.sum((preds == 1) & (y_true_np == 0)))
        fn = int(np.sum((preds == 0) & (y_true_np == 1)))
        tp = int(np.sum((preds == 1) & (y_true_np == 1)))
        cm_py = [[tn, fp], [fn, tp]]
    else:
        tn, fp, fn, tp = _cm_to_ints(cm)
        cm_py = [[tn, fp], [fn, tp]]

    # compute canonical metrics from confusion matrix
    prec = float(tp) / float(tp + fp) if (tp + fp) > 0 else 0.0
    rec = float(tp) / float(tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

    # accuracy: prefer evaluator's value if valid, else compute
    acc = _safe_num(m.get("accuracy")) if isinstance(m, dict) else None
    if acc is None or acc == 0.0:
        denom = tp + tn + fp + fn
        acc = (tp + tn) / denom if denom > 0 else 0.0

    return {
        "accuracy": float(_safe_num(acc)),
        "precision": float(_safe_num(prec)),
        "recall": float(_safe_num(rec)),
        "f1": float(_safe_num(f1)),
        "threshold": float(m.get("threshold", threshold)) if isinstance(m, dict) else float(threshold),
        "confusion_matrix": cm_py,
    }


# -------------------------------------------------------------------
# 6) PLOTS
# -------------------------------------------------------------------

def generate_plots(
    training_result: Dict[str, Any],
    plot_config: Dict[str, Any],
) -> Dict[str, str]:
    """
    Generate plots (loss curve, confusion matrix, decision boundary).

    plot_config may contain:
      - "output_dir": str
      - "prefix": str
      - "plot_loss": bool
      - "plot_confusion": bool
      - "plot_boundary": bool

    Returns dict with file paths of generated plots.
    """
    out_dir = plot_config.get("output_dir", "plots")
    prefix = plot_config.get("prefix", "run")
    os.makedirs(out_dir, exist_ok=True)

    paths: Dict[str, str] = {}

    # Loss curve
    if plot_config.get("plot_loss", True) and "loss_history" in training_result:
        loss_path = os.path.join(out_dir, f"{prefix}_loss.png")
        plot_loss_curve(
            training_result["loss_history"],
            title="Training Loss",
            filename=loss_path,
        )
        paths["loss_curve"] = loss_path

    # Confusion matrix
    if plot_config.get("plot_confusion", True) and "preds_prob1" in training_result:
        y_true = np.array(training_result["labels"])
        y_pred_probs = np.array(training_result["preds_prob1"])
        # Use central compute_metrics so behavior is consistent across codebase
        metrics = compute_metrics(y_true, y_pred_probs)
        cm = metrics["confusion_matrix"]
        cm_path = os.path.join(out_dir, f"{prefix}_confusion.png")
        plot_confusion(cm, filename=cm_path)
        paths["confusion_matrix"] = cm_path

    # Decision boundary (only if 2D features)
    if plot_config.get("plot_boundary", False):
        X = np.array(training_result["X"])
        if X.ndim == 2 and X.shape[1] == 2:
            boundary_path = os.path.join(out_dir, f"{prefix}_boundary.png")
            plot_decision_boundary(
                X=X,
                y=training_result["y"],
                fm_type=training_result["fm_type"],
                ansatz_type=training_result["ansatz_type"],
                n_layers=training_result["n_layers"],
                ansatz_params=training_result["final_params"],
                filename=boundary_path,
            )
            paths["decision_boundary"] = boundary_path

    return paths
