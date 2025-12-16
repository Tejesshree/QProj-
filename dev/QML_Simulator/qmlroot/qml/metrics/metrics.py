# qmlroot/qml/metrics/metrics.py
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

def evaluate_binary_classification(y_true, y_pred_probs, threshold=0.5):
    """Compute Accuracy, F1, and Confusion Matrix."""
    y_pred = (np.array(y_pred_probs) >= threshold).astype(int)
    acc = accuracy_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)
    cm = confusion_matrix(y_true, y_pred)
    return {"accuracy": acc, "f1_score": f1, "confusion_matrix": cm}
