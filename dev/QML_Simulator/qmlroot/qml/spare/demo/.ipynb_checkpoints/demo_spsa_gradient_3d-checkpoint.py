import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from qmlroot.qml.optimizer.training_loop import make_cost_fn
from qmlroot.qml.optimizer.spsa_optimizer import spsa_step
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass

# === Dataset: XOR ===
X = [[0,0],[0,1],[1,0],[1,1]]
y = [0,1,1,0]

fm_type = "zz_feature_map"
ansatz_type = "real_amp_ansatz"
n_layers = 1  # simpler surface visualization

# --- Build cost function ---
cost_fn = make_cost_fn(X, y, fm_type, ansatz_type, n_layers)

# --- Initialize parameters ---
init_run = run_dataset_forward_pass(X, y, fm_type, ansatz_type, n_layers)
params = init_run["ansatz_params_out"]

# pick any 2 params to visualize
param_keys = list(params.keys())[:2]
print(f"Visualizing parameters: {param_keys}")

# SPSA hyperparams
epochs = 25
alpha = 0.2
epsilon = 0.05

# --- record trajectory ---
theta_traj = []
loss_traj = []

for epoch in range(epochs):
    new_params, loss_plus, loss_minus, grad_est = spsa_step(
        params, cost_fn, alpha=alpha, epsilon=epsilon, return_grad=True
    )
    loss = (loss_plus + loss_minus) / 2
    loss_traj.append(loss)
    theta_traj.append([params[param_keys[0]], params[param_keys[1]]])
    params = new_params

theta_traj = np.array(theta_traj)

# === Build 3D surface for those two params ===
θ1_vals = np.linspace(-np.pi, np.pi, 50)
θ2_vals = np.linspace(-np.pi, np.pi, 50)
L_surface = np.zeros((len(θ1_vals), len(θ2_vals)))

for i, t1 in enumerate(θ1_vals):
    for j, t2 in enumerate(θ2_vals):
        test_params = params.copy()
        test_params[param_keys[0]] = t1
        test_params[param_keys[1]] = t2
        L_surface[i, j] = cost_fn(test_params)

# === Plot 3D surface with optimizer path ===
fig = plt.figure(figsize=(10, 7))
ax = fig.add_subplot(111, projection="3d")

Xsurf, Ysurf = np.meshgrid(θ1_vals, θ2_vals)
ax.plot_surface(Xsurf, Ysurf, L_surface.T, cmap="viridis", alpha=0.7, rstride=2, cstride=2)

# overlay the SPSA trajectory
ax.plot(theta_traj[:, 0], theta_traj[:, 1], loss_traj, color="red", marker="o", label="SPSA path")

ax.set_xlabel(param_keys[0])
ax.set_ylabel(param_keys[1])
ax.set_zlabel("Loss (MSE)")
ax.set_title("3D SPSA Optimization Path on Loss Landscape (XOR)")
ax.legend()
plt.tight_layout()
plt.show()
