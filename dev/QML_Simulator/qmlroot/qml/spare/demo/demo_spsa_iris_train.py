# qmlroot/qml/demo/demo_spsa_iris_train.py
import numpy as np
from sklearn.datasets import load_iris
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve

# === Load Iris Dataset (binary subset) ===
data = load_iris()
X = data.data
y = data.target

# Keep only Setosa (0) and Versicolor (1)
mask = y < 2
X = X[mask]
y = y[mask]
X = X[:, :2]  # Use first 2 features → 2 qubits

# Scale features to [0, π]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
X_scaled = (X_scaled - X_scaled.min()) / (X_scaled.max() - X_scaled.min()) * np.pi

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.3, random_state=42)
print(f"Training samples: {len(X_train)}, Testing samples: {len(X_test)}")

fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 2

# === Prepare cost function ===
cost_fn = make_cost_fn(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers)

# === Initialize parameters ===
init_run = run_dataset_forward_pass(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# === SPSA training ===
epochs = 40
lr = 0.45
eps = 0.05
losses = []

for epoch in range(epochs):
    params, loss_p, loss_m = spsa_step(params, cost_fn, alpha=lr, epsilon=eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {epoch:02d}] Loss={loss:.4f}")

if epoch % 5 == 0:
    preds = run_dataset_forward_pass(X_train, y_train, fm_type, ansatz_type, n_layers, ansatz_params=params)["preds_prob1"]
    acc = np.mean((np.array(preds) > 0.5) == y_train)
    print(f"→ Epoch {epoch}: Train accuracy = {acc:.2f}")


# === Final evaluation ===
final_train = run_dataset_forward_pass(X_train.tolist(), y_train.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)
final_test  = run_dataset_forward_pass(X_test.tolist(), y_test.tolist(), fm_type, ansatz_type, n_layers, ansatz_params=params)

train_metrics = evaluate_binary_classification(y_train.tolist(), final_train["preds_prob1"])
test_metrics  = evaluate_binary_classification(y_test.tolist(), final_test["preds_prob1"])

print("\n=== FINAL EVALUATION ===")
print("Train:", train_metrics)
print("Test: ", test_metrics)

# === Plot loss curve ===
plot_loss_curve(losses, title="SPSA Training Loss (Iris Binary)")
