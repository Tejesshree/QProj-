import json
import numpy as np
from qmlroot.qml.data.dataset_sampler_unsw_v2 import sample_unsw_dataset_v2
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.optimizers import spsa_update
from qmlroot.qml.metrics.metrics import evaluate_binary_classification
from qmlroot.qml.visuals.plot_utils import plot_loss_curve
from qmlroot.qml.visuals.confusion_plot import plot_confusion

config = json.load(open("qmlroot/qml/config/unsw_config.json"))

# Dataset loading
ds_cfg = config["dataset"]
data = sample_unsw_dataset_v2(
    csv_path=ds_cfg["path"],
    N=ds_cfg["n_rows"],
    n_features=ds_cfg["n_features"],
    test_size=ds_cfg["test_split"]
)

X_train, y_train = data["X_train"], data["y_train"]
X_test, y_test = data["X_test"], data["y_test"]

print("Loaded UNSW Dataset v2")
print(f"Train={len(X_train)}, Test={len(X_test)}")
print("Features:", data["columns"])

# QML Model
fm = config["qml_model"]["feature_map"]
ansatz = config["qml_model"]["ansatz"]
layers = config["qml_model"]["layers"]

# Cost function
cost_fn = make_cost_fn(X_train, y_train, fm, ansatz, layers)

# Initialize params
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass
init_data = run_dataset_forward_pass(X_train, y_train, fm, ansatz, layers)
params = init_data["ansatz_params_out"]

# Training loop
opt_cfg = config["optimizer"]
epochs = opt_cfg["epochs"]
lr = opt_cfg["lr"]
eps = opt_cfg["epsilon"]

losses = []

print("\n--- Training Started ---")
for ep in range(epochs):
    params, loss_p, loss_m = spsa_update(params, cost_fn, lr, eps)
    loss = (loss_p + loss_m) / 2
    losses.append(loss)
    print(f"[Epoch {ep:02d}] Loss={loss:.4f}")

# Final Evaluation
train_final = run_dataset_forward_pass(X_train, y_train, fm, ansatz, layers, ansatz_params=params)
test_final = run_dataset_forward_pass(X_test, y_test, fm, ansatz, layers, ansatz_params=params)

print("\n=== METRICS ===")
print("Train:", evaluate_binary_classification(y_train, train_final["preds_prob1"]))
print("Test:", evaluate_binary_classification(y_test,  test_final["preds_prob1"]))

plot_loss_curve(losses, title="UNSW-QML Loss Curve")
plot_confusion(evaluate_binary_classification(y_test,  test_final["preds_prob1"])["confusion_matrix"])
