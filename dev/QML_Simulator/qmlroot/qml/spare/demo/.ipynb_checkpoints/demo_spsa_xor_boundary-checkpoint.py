# ============================================================
# Quantum XOR Classification + Decision Boundary Visualization
# ============================================================

import numpy as np
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve
from qmlroot.qml.visuals.decision_boundary import plot_decision_boundary

# --- XOR dataset (2 features → 2 qubits) ---
X = np.array([[0,0],[0,1],[1,0],[1,1]], dtype=float)
y = np.array([0,1,1,0])

fm_type = "zz_feature_map"       # nonlinear feature embedding
ansatz_type = "real_amp_ansatz"  # trainable variational layer
n_layers = 2                     # depth
epochs = 30                      # training iterations
lr = 0.3
eps = 0.08

# ============================================================
# Define cost function (MSE for XOR)
# ============================================================
def cost_function(params):
    result = run_dataset_forward_pass(
        X.tolist(), y.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params
    )
    preds = np.array(result["preds_prob1"])
    loss = np.mean((preds - y) ** 2)
    return loss

# ============================================================
# Initialize parameters
# ============================================================
init_run = run_dataset_forward_pass(X.tolist(), y.tolist(), fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# ============================================================
# SPSA training loop
# ============================================================
losses = []
for epoch in range(epochs):
    params, loss_p, loss_m = spsa_step(params, cost_function, alpha=lr, epsilon=eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {epoch:02d}] Loss={loss:.4f}")

# ============================================================
# Evaluation
# ============================================================
final = run_dataset_forward_pass(X.tolist(), y.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)
preds = final["preds_prob1"]
metrics = evaluate_binary_classification(y, preds)

print("\n=== FINAL EVALUATION ===")
print(metrics)

# ============================================================
# Plots
# ============================================================
plot_loss_curve(losses, title="SPSA Training Loss (XOR)")

# Decision boundary (2D)
plot_decision_boundary(
    X, y,
    fm_type=fm_type,
    ansatz_type=ansatz_type,
    n_layers=n_layers,
    params=params,
    title="Quantum Decision Boundary (XOR)"
)
