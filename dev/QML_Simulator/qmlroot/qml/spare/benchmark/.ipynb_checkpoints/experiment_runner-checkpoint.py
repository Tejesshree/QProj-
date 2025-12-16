# qmlroot/qml/benchmark/experiment_runner.py
import numpy as np, time, os
from datetime import datetime
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve
from qmlroot.qml.visuals.decision_boundary import plot_decision_boundary

LOG_DIR = "qmlroot/qml/benchmark/logs"
PLOT_DIR = "qmlroot/qml/benchmark/plots"

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(os.path.join(PLOT_DIR, "loss_curves"), exist_ok=True)
os.makedirs(os.path.join(PLOT_DIR, "boundaries"), exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
log_file = os.path.join(LOG_DIR, f"benchmark_log_{timestamp}.txt")

def log(msg):
    print(msg)
    with open(log_file, "a") as f:
        f.write(msg + "\n")

def run_experiment(fm_type, ansatz_type, n_layers, dataset_name="xor", epochs=20, lr=0.2, eps=0.05):
    """Run one experiment and return summarized metrics."""
    # === Load dataset ===
    if dataset_name == "xor":
        X = np.array([[0,0],[0,1],[1,0],[1,1]])
        y = np.array([0,1,1,0])
    elif dataset_name == "iris":
        from sklearn.datasets import load_iris
        from sklearn.preprocessing import MinMaxScaler
        data = load_iris()
        X = data.data[data.target != 2][:, :2]
        y = data.target[data.target != 2]
        X = MinMaxScaler().fit_transform(X)
    else:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    log(f"\n▶ Running [{dataset_name.upper()}] ({fm_type}, {ansatz_type}, L={n_layers}) ...")

    # === Define cost ===
    cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)

    # === Initialize ===
    init = run_dataset_forward_pass(X.tolist(), y.tolist(), fm_type, ansatz_type, n_layers)
    params = init["ansatz_params_out"]

    # === Train ===
    losses, start = [], time.time()
    for epoch in range(epochs):
        params, loss_p, loss_m = spsa_step(params, cost_fn, alpha=lr, epsilon=eps)
        loss = (loss_p + loss_m) / 2
        losses.append(loss)
        if epoch % 5 == 0 or epoch == epochs-1:
            log(f"  Epoch {epoch:02d} | Loss={loss:.4f}")
    elapsed = time.time() - start

    # === Evaluate ===
    final = run_dataset_forward_pass(X.tolist(), y.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)
    preds = final["preds_prob1"]
    metrics = evaluate_binary_classification(y, preds)

    # === Save plots ===
    loss_path = os.path.join(PLOT_DIR, "loss_curves", f"{dataset_name}_{fm_type}_{ansatz_type}_L{n_layers}.png")
    plot_loss_curve(losses, title=f"{dataset_name.upper()} Loss", filename=loss_path)

    boundary_path = os.path.join(PLOT_DIR, "boundaries", f"{dataset_name}_{fm_type}_{ansatz_type}_L{n_layers}.png")
    plot_decision_boundary(X, y, fm_type, ansatz_type, n_layers, params,
                           title=f"{dataset_name.upper()} Decision Boundary", filename=boundary_path)

    # === Simulation metrics ===
    sim = {
        "total_time": round(elapsed, 4),
        "n_qubits": len(X[0]),
        "n_gates": len(final["first_state_circuit"].components) if final["first_state_circuit"] else None
    }

    result = {
        "dataset": dataset_name,
        "fm": fm_type,
        "ansatz": ansatz_type,
        "layers": n_layers,
        "accuracy": metrics["accuracy"],
        "f1": metrics["f1_score"],
        "loss": float(losses[-1]),
        **sim
    }

    log(f"  ✅ Done | Acc={result['accuracy']:.3f}, F1={result['f1']:.3f}, Time={result['total_time']:.2f}s")
    return result
