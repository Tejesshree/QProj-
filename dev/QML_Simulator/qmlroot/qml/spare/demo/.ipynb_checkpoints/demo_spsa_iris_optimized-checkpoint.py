# ===============================================================
# Quantum Iris Binary Classification — Optimized SPSA Version
# ===============================================================

import numpy as np
from sklearn.datasets import load_iris
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve

# ===============================================================
# 1️⃣ Load and preprocess dataset
# ===============================================================
data = load_iris()
X = data.data
y = data.target

# Keep Setosa (0) and Versicolor (1)
mask = y < 2
X = X[mask]
y = y[mask]

# Use 3 features → 3 qubits
X = X[:, :3]

# Normalize to [0, π]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
X_scaled = (X_scaled - X_scaled.min()) / (X_scaled.max() - X_scaled.min()) * np.pi

# Split train/test
X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.3, random_state=42)
print(f"Training samples: {len(X_train)}, Testing samples: {len(X_test)}")

# ===============================================================
# 2️⃣ Define model configuration
# ===============================================================
fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 3  # deeper ansatz for more expressivity

# ===============================================================
# 3️⃣ Define cost function (cross-entropy loss)
# ===============================================================
def cost_function(params):
    result = run_dataset_forward_pass(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)
    preds = np.clip(np.array(result["preds_prob1"]), 1e-8, 1 - 1e-8)
    labels = np.array(y_train)
    loss = -np.mean(labels * np.log(preds) + (1 - labels) * np.log(1 - preds))
    return loss

# ===============================================================
# 4️⃣ Initialize parameters
# ===============================================================
init_run = run_dataset_forward_pass(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# ===============================================================
# 5️⃣ SPSA training loop
# ===============================================================
epochs = 40
lr = 0.35
eps = 0.08
losses = []

for epoch in range(epochs):
    params, loss_p, loss_m = spsa_step(params, cost_function, alpha=lr, epsilon=eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {epoch:02d}] Loss={loss:.4f}")

# ===============================================================
# 6️⃣ Final evaluation
# ===============================================================
final_train = run_dataset_forward_pass(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)
final_test = run_dataset_forward_pass(X_test.tolist(), y_test.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)

train_metrics = evaluate_binary_classification(y_train.tolist(), final_train["preds_prob1"])
test_metrics = evaluate_binary_classification(y_test.tolist(), final_test["preds_prob1"])

print("\n=== FINAL EVALUATION ===")
print("Train:", train_metrics)
print("Test: ", test_metrics)

# ===============================================================
# 7️⃣ Plot training loss
# ===============================================================
plot_loss_curve(losses, title="Optimized SPSA Training Loss (Iris Binary)")

from qmlroot.qml.visuals.decision_boundary import plot_decision_boundary

# Only use 2 features for visualization
X_vis = X_scaled[:, :2]
X_train_vis, X_test_vis, y_train_vis, y_test_vis = train_test_split(X_vis, y, test_size=0.3, random_state=42)

# Visualize decision boundary on train data
plot_decision_boundary(
    X_train_vis, 
    y_train_vis, 
    fm_type="zz_feature_map",
    ansatz_type="real_amp_ansatz",
    n_layers=3,
    params=params,
    title="Quantum Decision Boundary (Iris Binary)"
)

