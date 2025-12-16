# qmlroot/qml/optimizer/training_loop.py

import os
import numpy as np
from datetime import datetime

from qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qml.optimizer.gradients import finite_diff_grad_params
from qml.qmlcir.circuit_visualizer import summarize_circuit


def mse_loss(y_true, y_pred):
    """Mean squared error between labels and predicted probabilities."""
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    return float(np.mean((y_true - y_pred) ** 2))


def make_cost_fn(X, y, fm_type, ansatz_type, n_layers, fm_entanglement="linear"):
    """Wrap forward pass into cost function C(params)."""
    def cost_fn(ansatz_params):
        result = run_dataset_forward_pass(
            X=X,
            y=y,
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            ansatz_params=ansatz_params,
            fm_entanglement=fm_entanglement,
            visualize_first_sample=False,
        )
        preds = result["preds_prob1"]
        return mse_loss(y, preds)
    return cost_fn


def train_vqa_model(
    X,
    y,
    fm_type,
    ansatz_type,
    n_layers=2,
    init_params=None,
    n_epochs=20,
    lr=0.1,
    eps=1e-2,
    fm_entanglement="linear",
    verbose=True,
):
    """
    Hybrid quantum-classical training loop with detailed logging.

    Saves per-epoch simulation metrics and circuit summaries in a log file.
    """
    # --- 1️⃣ Setup log directory ---
    log_dir = "training_logs"
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_file = os.path.join(log_dir, f"session_{timestamp}.txt")

    # --- 2️⃣ Initialize parameters ---
    if init_params is None:
        warmup = run_dataset_forward_pass(
            X=X, y=y, fm_type=fm_type, ansatz_type=ansatz_type,
            n_layers=n_layers, ansatz_params=None, visualize_first_sample=True
        )
        params = dict(warmup["ansatz_params_out"])
    else:
        params = dict(init_params)

    cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)
    loss_history = []

    # --- 3️⃣ Start log file ---
    with open(session_file, "w") as f:
        f.write(f"=== TRAINING SESSION START ===\n")
        f.write(f"Timestamp: {timestamp}\n")
        f.write(f"Feature Map: {fm_type}\n")
        f.write(f"Ansatz: {ansatz_type}\n")
        f.write(f"Layers: {n_layers}\n")
        f.write(f"Learning rate: {lr}, Eps: {eps}\n\n")

    # --- 4️⃣ Training Loop ---
    for epoch in range(n_epochs):
        result = run_dataset_forward_pass(
            X=X, y=y, fm_type=fm_type, ansatz_type=ansatz_type,
            n_layers=n_layers, ansatz_params=params, fm_entanglement=fm_entanglement,
            visualize_first_sample=False,
        )
        preds = result["preds_prob1"]
        loss = mse_loss(y, preds)
        loss_history.append(loss)

        # --- Compute Gradients ---
        grads = finite_diff_grad_params(cost_fn, params, eps=eps)

        # --- Parameter update ---
        for k in params:
            params[k] = params[k] - lr * grads[k]

        # --- Print concise summary ---
        if verbose:
            print(f"[Epoch {epoch:02d}] Loss = {loss:.4f}  |  Avg Pred(1) = {np.mean(preds):.3f}")

        # --- Write detailed log ---
        with open(session_file, "a") as f:
            f.write(f"\n===== EPOCH {epoch} =====\n")
            f.write(f"Loss = {loss:.6f}\n")
            f.write(f"Preds P(1): {np.round(preds,3).tolist()}\n")

            # Log circuit structure
            f.write("\n--- FEATURE MAP CIRCUIT ---\n")
            f.write(summarize_circuit(result.get("first_state_circuit", None) or "N/A"))
            f.write("\n\n--- ANSATZ PARAMETERS ---\n")
            for k, v in params.items():
                f.write(f"{k:20s}: {v:.6f}\n")

            # Metrics and resource info (if present)
            if "metrics" in result:
                f.write("\n--- SIMULATION METRICS ---\n")
                f.write(str(result["metrics"]) + "\n")

    # --- 5️⃣ Wrap up ---
    with open(session_file, "a") as f:
        f.write("\n=== TRAINING COMPLETE ===\n")
        f.write(f"Final Loss History: {np.round(loss_history, 4).tolist()}\n")

    print(f"\n✅ Training logs saved to: {session_file}")

    return {
        "final_params": params,
        "loss_history": loss_history,
        "last_preds": preds,
        "labels": y,
        "log_file": session_file
    }
