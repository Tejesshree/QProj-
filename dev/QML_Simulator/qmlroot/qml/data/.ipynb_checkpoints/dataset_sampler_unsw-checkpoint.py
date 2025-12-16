import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler

def load_unsw(csv_path):
    df = pd.read_csv(csv_path)

    # UNSW has either "label" or "attack_cat"
    if "label" in df.columns:
        df["label"] = df["label"].astype(int)

    elif "attack_cat" in df.columns:
        df["label"] = (df["attack_cat"] != "Normal").astype(int)

    else:
        raise ValueError("No label column found in dataset.")

    return df


def sample_unsw_dataset(csv_path, N=150, n_features=6, random_state=42):
    """
    Loads UNSW, samples N rows, selects n_features numeric cols, scales them.
    """

    df = load_unsw(csv_path)

    # Numeric columns (excluding label)
    num_cols = df.select_dtypes(include=[np.number]).columns
    num_cols = [c for c in num_cols if c != "label"]

    # Balanced binary sample
    normal = df[df.label == 0].sample(N//2, random_state=random_state)
    attack = df[df.label == 1].sample(N//2, random_state=random_state)
    sample = pd.concat([normal, attack]).sample(frac=1, random_state=random_state)

    # Select first n_features numeric columns
    feat_cols = num_cols[:n_features]

    X = sample[feat_cols].values
    y = sample["label"].tolist()

    # Scale
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    return {
        "X": X_scaled.tolist(),
        "y": y,
        "columns": feat_cols,
        "size": len(sample),
        "scaler": scaler
    }
