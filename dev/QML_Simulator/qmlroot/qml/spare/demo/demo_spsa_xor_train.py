# qmlroot/qml/demo/demo_spsa_xor_train.py
import numpy as np
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve

# === XOR dataset ===
X = [[0,0],[0,1],[1,0],[1,1]]
y = [0,1,1,0]

fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 2

# Prepare cost function
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)

# Randomly initialize parameters
init_run = run_dataset_forward_pass(X, y, fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# Training
epochs = 15
lr = 0.2
eps = 0.05
losses = []

for epoch in range(epochs):
    params, loss_p, loss_m = spsa_step(params, cost_fn, alpha=lr, epsilon=eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {epoch:02d}] Loss={loss:.4f}")

# Final evaluation
final = run_dataset_forward_pass(X, y, fm_type, ansatz_type, n_layers, ansatz_params=params)
preds = final["preds_prob1"]
metrics = evaluate_binary_classification(y, preds)

print("\n=== FINAL EVALUATION ===")
print(metrics)
plot_loss_curve(losses, title="SPSA Training Loss (XOR)")
