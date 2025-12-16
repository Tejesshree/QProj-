# qmlroot/qml/qmlcir/demo_training_trainloop.py

import numpy as np
from qmlroot.qml.optimizer.training_loop import train_vqa_model

# Small fake dataset: 3-qubit inputs, binary labels
X = [
    [0.1, 0.4, 0.7],
    [0.2, 0.5, 0.9],
    [0.9, 0.1, 0.3],
    [0.4, 0.6, 0.2],
]
y = [0, 1, 1, 0]   # toy labels

if __name__ == "__main__":
    result = train_vqa_model(
        X=X,
        y=y,
        fm_type="zz_feature_map",
        ansatz_type="real_amp_ansatz",
        n_layers=2,
        n_epochs=10,
        lr=0.1,
        eps=1e-2,
        verbose=True,
    )

    print("\n=== TRAINING SUMMARY ===")
    print("Final loss history:", [round(l, 4) for l in result["loss_history"]])
    print("Labels:         ", result["labels"])
    print("Final P(1) preds:", [round(p, 3) for p in result["last_preds"]])
    print("Num params:", len(result["final_params"]))
