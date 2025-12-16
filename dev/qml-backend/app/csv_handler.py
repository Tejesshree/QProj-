# app/csv_handler.py
"""
CSV loading, preview, and preprocessing utilities.
"""

import os
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
from sklearn.preprocessing import MinMaxScaler, StandardScaler, RobustScaler
from sklearn.decomposition import PCA


def load_csv_safe(csv_path: str, nrows: Optional[int] = None) -> pd.DataFrame:
    """Load CSV file safely, with error handling."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    try:
        df = pd.read_csv(csv_path, nrows=nrows)
        return df
    except Exception as e:
        raise ValueError(f"Failed to read CSV: {str(e)}")


def preview_csv(csv_path: str, top_k: int = 5) -> Dict[str, Any]:
    """
    Load CSV and return preview info:
    - top_k rows
    - all column names
    - data types
    - basic stats
    - dataset metadata
    """
    # Load just preview rows
    df_preview = load_csv_safe(csv_path, nrows=top_k)
    
    # Load full file to get actual row count
    df_full = load_csv_safe(csv_path)
    
    # Extract dataset name from file path
    import os
    dataset_name = os.path.splitext(os.path.basename(csv_path))[0]
    
    return {
        "columns": df_preview.columns.tolist(),
        "dtypes": {col: str(df_preview[col].dtype) for col in df_preview.columns},
        "rows": df_preview.to_dict(orient="records"),
        "shape": {"rows": len(df_preview), "cols": len(df_preview.columns)},
        "sample_row_count": len(df_preview),
        "file_path": csv_path,
        # Dataset metadata
        "dataset_info": {
            "name": dataset_name,
            "total_samples": len(df_full),
            "total_features": len(df_full.columns),
        }
    }


def load_and_preprocess(
    csv_path: str,
    feature_columns: List[str],
    label_column: str,
    preprocessing: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Load CSV, select columns, apply preprocessing, split into X and y.
    
    Args:
        csv_path: Path to CSV file
        feature_columns: List of column names for features
        label_column: Column name for labels
        preprocessing: Dict with keys:
            - method: "minmax", "standard", "robust", or None
            - test_split: float (0.0-1.0) for train/test split
    
    Returns:
        Dict with X, y (and optionally X_train, X_test, y_train, y_test, scaler)
    """
    if preprocessing is None:
        preprocessing = {}
    
    # Load full CSV
    df = load_csv_safe(csv_path)
    
    # Validate columns exist
    missing = set(feature_columns + [label_column]) - set(df.columns)
    if missing:
        raise ValueError(f"Columns not found in CSV: {missing}")
    
    # Extract features and labels
    X = df[feature_columns].values.astype(float)
    y = df[label_column].values.astype(int)
    
    # Apply preprocessing
    scaler = None
    preproc_method = preprocessing.get("method", None)
    if preproc_method == "minmax":
        scaler = MinMaxScaler()
        X = scaler.fit_transform(X)
    elif preproc_method == "standard":
        scaler = StandardScaler()
        X = scaler.fit_transform(X)
    elif preproc_method == "robust":
        scaler = RobustScaler()
        X = scaler.fit_transform(X)
    elif preproc_method == "pca":
        # PCA: reduce to min(n_components, n_features)
        # Allow user to specify n_components or default to min(5, n_features)
        n_components = preprocessing.get("pca_components", min(5, X.shape[1]))
        n_components = min(n_components, X.shape[1])  # Ensure it doesn't exceed available features
        scaler = PCA(n_components=n_components)
        X = scaler.fit_transform(X)
    
    result = {
        "X": X,
        "y": y,
        "n_features": len(feature_columns),
        "n_samples": len(X),
        "feature_columns": feature_columns,
        "label_column": label_column,
        # Class information
        "classes": int(len(np.unique(y))),
        "class_distribution": {int(k): int(v) for k, v in zip(*np.unique(y, return_counts=True))},
    }
    
    if scaler is not None:
        result["scaler"] = scaler
    
    # Optionally split into train/test
    test_split = preprocessing.get("test_split", 0.0)
    if test_split > 0:
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=test_split,
            random_state=42,
            stratify=y
        )
        result.update({
            "X_train": X_train,
            "X_test": X_test,
            "y_train": y_train,
            "y_test": y_test,
        })
    
    return result
