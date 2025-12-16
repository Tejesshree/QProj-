import numpy as np
import matplotlib.pyplot as plt
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass

# === Dataset: XOR ===
X = [[0,0],[0,1],[1,0],[1,1]]
y = [0,1,1,0]

fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 2

# --- Build cost function ---
cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)

# --- Initialize parameters ---
init_run = run_dataset_forward_pass(X, y, fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# --- SPSA Hyperparams ---
epochs = 30
alpha = 0.2
epsilon = 0.05

# --- Tracking ---
losses = []
grad_norms = []

for epoch in range(epochs):
    # get random Δ and compute stochastic gradient
    new_params, loss_plus, loss_minus, grad_est = spsa_step(
        params, cost_fn, alpha=alpha, epsilon=epsilon, return_grad=True
    )

    # average loss from the two perturbed evals
    loss = (loss_plus + loss_minus) / 2
    losses.append(loss)
    grad_norm = np.linalg.norm(list(grad_est.values()))
    grad_norms.append(grad_norm)

    # update
    params = new_params
    print(f"[Epoch {epoch:02d}] Loss={loss:.4f}, |grad|={grad_norm:.4f}")

# --- Visualization ---
fig, ax = plt.subplots(2, 1, figsize=(7, 7))

# Loss evolution
ax[0].plot(losses, marker='o', color='blue', label='Loss')
ax[0].set_title("SPSA Loss Convergence (XOR)")
ax[0].set_xlabel("Epoch")
ax[0].set_ylabel("MSE Loss")
ax[0].grid(True)
ax[0].legend()

# Gradient norm evolution
ax[1].plot(grad_norms, marker='x', color='red', label='‖∇L‖ (SPSA estimate)')
ax[1].set_title("SPSA Gradient Magnitude vs Epoch")
ax[1].set_xlabel("Epoch")
ax[1].set_ylabel("Gradient Norm")
ax[1].grid(True)
ax[1].legend()

plt.tight_layout()
plt.show()
