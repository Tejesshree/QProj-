from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Literal


class DatasetConfig(BaseModel):
    source: Optional[str] = "csv_upload"
    csv_path: Optional[str] = None
    label_column: Optional[str] = "label"
    feature_columns: Optional[List[str]] = None
    normalize: Optional[bool] = True
    sample_limit: Optional[int] = 200


class FeatureMapConfig(BaseModel):
    type: str = "zz_feature_map"   # "ry_feature_map", etc.
    scale: Optional[float] = None
    n_qubits: Optional[int] = None
    entanglement: Literal["linear", "circular", "full", "none"] = "linear"


class AnsatzConfig(BaseModel):
    type: str = "real_amp_ansatz"  # or "hea_ansatz"
    layers: int = 2
    init: str = "random"
    n_qubits: Optional[int] = None


class ModelConfig(BaseModel):
    n_qubits: int
    feature_map: FeatureMapConfig
    ansatz: AnsatzConfig


class TrainingConfig(BaseModel):
    type: str = "spsa"   # "spsa" or "finite_diff"
    lr: float = 0.2
    epsilon: float = 0.05
    epochs: int = 20
    shots: int = 1024


class MetricsConfig(BaseModel):
    compute: List[str] = ["accuracy", "loss_curve"]
    visualize: List[str] = ["circuit_ascii", "loss_curve"]


class PipelineConfig(BaseModel):
    dataset: DatasetConfig
    model: ModelConfig
    training: TrainingConfig
    metrics: MetricsConfig


# ---------- Response models ----------

class PlotInfo(BaseModel):
    name: str
    url: str  # relative or absolute path to PNG


class PipelineResult(BaseModel):
    metrics: Dict[str, Any]          # e.g. {"accuracy": 0.92}
    plots: List[PlotInfo]           # e.g. [{"name": "loss_curve", "url": "/static/loss_curve.png"}]
    circuit_ascii: Optional[str] = None
    logs: Optional[List[str]] = None
