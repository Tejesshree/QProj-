import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

def load_unsw_v2(csv_path):
    df = pd.read_csv(csv_path)

    if "label" in df.columns:
        df["label"] = df["label"].astype(int)
    elif "attack_cat" in df.columns:
        df["label"] = (df["attack_cat"] != "Normal").astype(int)
    else:
        raise ValueError("No label column found.")

    return df


def sample_unsw_dataset_v2(csv_path, N=200, n_features=5, test_size=0.3, random_state=42):
    df = load_unsw_v2(csv_path)

    # Numeric columns except label
    num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c != "label"]

    # Balanced sampling
    normal = df[df.label == 0].sample(N//2, random_state=random_state)
    attack = df[df.label == 1].sample(N//2, random_state=random_state)
    sample = pd.concat([normal, attack]).sample(frac=1, random_state=random_state)

    # Select good numeric features (remove constant columns)
    num_cols = [c for c in num_cols if sample[c].nunique() > 5]
    chosen = num_cols[:n_features]

    X = sample[chosen].values
    y = sample["label"].values

    # Scale
    scaler = StandardScaler()
    X = scaler.fit_transform(X)

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    return {
        "X_train": X_train.tolist(),
        "y_train": y_train.tolist(),
        "X_test": X_test.tolist(),
        "y_test": y_test.tolist(),
        "columns": chosen,
        "scaler": scaler,
        "n_features": len(chosen),
        "train_size": len(X_train),
        "test_size": len(X_test)
    }
