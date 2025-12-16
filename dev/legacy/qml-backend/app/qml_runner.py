from pathlib import Path
from typing import List, Dict, Any

import numpy as np
import matplotlib.pyplot as plt

from .models import PipelineConfig, PipelineResult, PlotInfo

# adjust to your real path if needed
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

PLOTS_DIR = UPLOAD_DIR / "plots"
PLOTS_DIR.mkdir(exist_ok=True)


def run_qml_pipeline(cfg: PipelineConfig) -> PipelineResult:
    """
    Main adapter from PipelineConfig -> your simulator -> PipelineResult.
    Replace the TODO section with calls to your existing QML code.
    """

    logs: List[str] = []
    metrics: Dict[str, Any] = {}
    plot_infos: List[PlotInfo] = []
    circuit_ascii: str = ""

    logs.append("Starting QML pipeline...")
    logs.append(f"Dataset source: {cfg.dataset.source}")
    logs.append(f"Model n_qubits: {cfg.model.n_qubits}")
    logs.append(f"Feature map type: {cfg.model.feature_map.type}")
    logs.append(f"Ansatz type: {cfg.model.ansatz.type}")
    logs.append(f"Training optimizer: {cfg.training.type}")

    # -------------------------------
    # TODO: INTEGRATE YOUR SIMULATOR
    # -------------------------------
    # This block is *pseudocode* showing where your existing
    # simulator functions plug in.
    #
    # from qml_sim.data import load_dataset
    # from qml_sim.circuits import build_feature_map, build_ansatz, bind_circuit
    # from qml_sim.training import run_training
    # from qml_sim.visualize import get_ascii_circuit
    #
    # X, y = load_dataset(
    #     csv_path=cfg.dataset.csv_path,
    #     label_column=cfg.dataset.label_column,
    #     feature_columns=cfg.dataset.feature_columns,
    #     normalize=cfg.dataset.normalize,
    #     sample_limit=cfg.dataset.sample_limit,
    # )
    #
    # fm = build_feature_map(cfg.model.feature_map, n_qubits=cfg.model.n_qubits)
    # ans = build_ansatz(cfg.model.ansatz, n_qubits=cfg.model.n_qubits)
    # circuit = bind_circuit(fm, ans)
    #
    # train_result = run_training(
    #     X=X,
    #     y=y,
    #     circuit=circuit,
    #     optimizer_cfg=cfg.training,
    #     metrics_cfg=cfg.metrics,
    # )
    #
    # accuracy = train_result["accuracy"]
    # loss_history = train_result["loss_history"]  # list of floats
    # circuit_ascii = get_ascii_circuit(circuit)
    #
    # metrics["accuracy"] = accuracy
    # metrics["final_loss"] = float(loss_history[-1])

    # -------------------------------
    # For now, we simulate metrics + loss curve,
    # so your frontend can be wired up immediately.
    # Replace this with real results later.
    # -------------------------------
    epochs = cfg.training.epochs
    loss_history = np.exp(-0.3 * np.arange(epochs)) + 0.02 * np.random.randn(epochs)
    loss_history = loss_history.clip(min=0.0)

    metrics["accuracy"] = float(np.random.uniform(0.7, 0.95))
    metrics["final_loss"] = float(loss_history[-1])

    circuit_ascii = (
        "q0: ──H────■────RZ(θ1)──\n"
        "          │\n"
        "q1: ──────X────RY(θ2)──"
    )

    # -------------------------------
    # Save loss curve plot if requested
    # -------------------------------
    if "loss_curve" in cfg.metrics.visualize:
        fig_path = PLOTS_DIR / "loss_curve.png"
        plt.figure()
        plt.plot(range(1, epochs + 1), loss_history, marker="o")
        plt.xlabel("Epoch")
        plt.ylabel("Loss")
        plt.title("Training Loss Curve")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(fig_path)
        plt.close()

        plot_infos.append(PlotInfo(name="loss_curve", url=f"/static/plots/loss_curve.png"))

    logs.append("Pipeline finished.")
    logs.append(f"Accuracy: {metrics['accuracy']:.3f}")
    logs.append(f"Final loss: {metrics['final_loss']:.4f}")

    return PipelineResult(
        metrics=metrics,
        plots=plot_infos,
        circuit_ascii=circuit_ascii,
        logs=logs,
    )
