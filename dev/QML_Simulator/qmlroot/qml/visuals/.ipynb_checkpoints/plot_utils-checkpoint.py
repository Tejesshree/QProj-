# qmlroot/qml/visuals/plot_utils.py
import matplotlib.pyplot as plt
import os

def plot_loss_curve(losses, title="Training Loss", filename=None):
    """Plot the loss curve. If filename is given, save it instead of showing."""
    plt.figure(figsize=(6,4))
    plt.plot(range(len(losses)), losses, marker="o", linewidth=1.5)
    plt.title(title)
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    if filename:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        plt.savefig(filename, dpi=300)
        plt.close()
    else:
        plt.show()
