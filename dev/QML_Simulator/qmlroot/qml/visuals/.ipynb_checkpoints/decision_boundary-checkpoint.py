# qmlroot/qml/visuals/decision_boundary.py
import numpy as np
import matplotlib.pyplot as plt
import os
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass

def plot_decision_boundary(X, y, fm_type, ansatz_type, n_layers, ansatz_params,
                           title="Decision Boundary", filename=None):
    """Visualize QML model predictions over a feature grid. 
       If filename is provided, save plot instead of showing."""
    
    # Define a fine mesh over the feature space
    x_min, x_max = X[:, 0].min() - 0.1, X[:, 0].max() + 0.1
    y_min, y_max = X[:, 1].min() - 0.1, X[:, 1].max() + 0.1
    xx, yy = np.meshgrid(np.linspace(x_min, x_max, 100),
                         np.linspace(y_min, y_max, 100))
    
    grid_points = np.c_[xx.ravel(), yy.ravel()]
    
    # Get model predictions on the grid
    preds = run_dataset_forward_pass(
        X=grid_points.tolist(),
        y=[0] * len(grid_points),   # dummy labels
        fm_type=fm_type,
        ansatz_type=ansatz_type,
        n_layers=n_layers,
        ansatz_params=ansatz_params,
        visualize_first_sample=False
    )["preds_prob1"]

    # Convert to probability map
    Z = np.array(preds).reshape(xx.shape)
    
    # === Plot ===
    plt.figure(figsize=(6, 5))
    plt.contourf(xx, yy, Z, levels=30, cmap="coolwarm", alpha=0.8)
    plt.colorbar(label="P(1) output")
    plt.scatter(X[:, 0], X[:, 1], c=y, cmap="bwr", edgecolor="k", s=60)
    plt.title(title)
    plt.xlabel("Feature 1")
    plt.ylabel("Feature 2")
    plt.tight_layout()

    # === Save or show ===
    if filename:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        plt.savefig(filename, dpi=300)
        plt.close()
    else:
        plt.show()
