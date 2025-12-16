import numpy as np
from qmlroot.qml.data.dataset_sampler_unsw import sample_unsw_dataset
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass

# ============================
# 1. Load Dataset
# ============================

DATA_PATH = "/home/janani/datasets/UNSW-NB15/UNSW-NB15.csv"  # change if needed

dataset = sample_unsw_dataset(
    csv_path=DATA_PATH,
    N=150,             # perfect for 6 qubits
    n_features=6
)

X = dataset["X"]
y = dataset["y"]

print("Dataset loaded successfully.")
print("Samples:", dataset["size"])
print("Feature columns:", dataset["columns"])

# ============================
# 2. QML Settings
# ============================

fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 2

cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)

# Initialize parameters
init_pass = run_dataset_forward_pass(X, y, fm_type, ansatz_type, n_layers)
params = init_pass["ansatz_params_out"]

# ============================
# 3. SPSA Training
# ============================

epochs = 25
lr = 0.1
eps = 0.05
losses = []

print("\n--- TRAINING START ---")
for ep in range(epochs):
    params, loss_p, loss_m = spsa_step(params, cost_fn, alpha=lr, epsilon=eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {ep:02d}] Loss={loss:.4f}")

# ============================
# 4. Final Evaluation
# ============================

final_run = run_dataset_forward_pass(
    X, y, fm_type, ansatz_type, n_layers, ansatz_params=params
)

preds = final_run["preds_prob1"]
metrics = evaluate_binary_classification(y, preds)

print("\n=== FINAL UNSW-QML METRICS ===")
print(metrics)

plot_loss_curve(losses, title="UNSW SPSA Training Loss")
