"""
Pydantic schemas for MongoDB documents.
These define the structure of documents stored in MongoDB collections.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class JobStatus(str, Enum):
    """Enum for job status values."""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DatasetMetadata(BaseModel):
    """Metadata for a dataset."""
    filename: str
    filepath: str
    size_bytes: int
    rows: int
    columns: list[str]
    dtypes: Dict[str, str]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    hash: str  # SHA256 hash for caching


class PreprocessingConfig(BaseModel):
    """Preprocessing configuration."""
    method: Optional[str] = None  # "minmax", "standard", etc.
    test_split: Optional[float] = 0.2
    random_state: Optional[int] = 42
    feature_columns: Optional[List[str]] = None
    label_column: Optional[str] = None


class DatasetDocument(BaseModel):
    """MongoDB document for datasets."""
    dataset_id: str = Field(..., alias="_id")
    metadata: DatasetMetadata
    preprocessing: PreprocessingConfig
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class ModelConfig(BaseModel):
    """Model configuration."""
    fm_type: str
    ansatz_type: str
    layers: int
    entanglement: str  # "linear", "circular", "full", "none"


class TrainingConfig(BaseModel):
    """Training configuration."""
    optimizer: str
    epochs: int
    lr: float
    epsilon: float


class JobPayload(BaseModel):
    """Complete job payload."""
    dataset: Dict[str, Any]
    model: ModelConfig
    training: TrainingConfig


class JobDocument(BaseModel):
    """MongoDB document for training jobs."""
    job_id: str = Field(..., alias="_id")
    user_id: Optional[str] = None  # User who created the job
    status: JobStatus = JobStatus.QUEUED
    payload: JobPayload
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    progress: int = 0  # 0-100
    
    class Config:
        populate_by_name = True
        json_encoders = {
            JobStatus: lambda v: v.value
        }


class MetricsDocument(BaseModel):
    """Training metrics."""
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    auc: Optional[float] = None
    confusion_matrix: Optional[List[List[int]]] = None
    custom_metrics: Optional[Dict[str, Any]] = None


class TrainingResultDocument(BaseModel):
    """MongoDB document for training results."""
    job_id: str = Field(..., alias="_id")
    dataset_id: str
    model_cfg: ModelConfig = Field(..., alias="model_config")
    training_cfg: TrainingConfig = Field(..., alias="training_config")
    
    # Training data
    loss_history: List[float]
    preds: List[float]
    labels: List[float]
    final_params: Dict[str, Any]
    
    # Metrics (stored as plain dict for flexibility)
    metrics: Dict[str, Any]
    
    # Performance data
    performance: Optional[Dict[str, Any]] = None
    circuit_summary: Optional[Dict[str, Any]] = None
    # state_summary may be a dict or a list depending on the simulator output (e.g. state vector)
    # Accept a flexible structure to avoid validation errors when simulator returns a list
    state_summary: Optional[Any] = None
    simulator_metrics: Optional[Dict[str, Any]] = None
    circuit_ascii: Optional[str] = None
    
    # Circuit export/import support
    circuit_json: Optional[str] = None  # Full circuit as JSON string
    circuit_metadata: Optional[Dict[str, Any]] = None  # Reproducibility metadata
    
    # Plot references (stored as file paths or URLs)
    plots: Optional[Dict[str, str]] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    training_duration_seconds: Optional[float] = None
    
    class Config:
        populate_by_name = True


class DatasetCacheDocument(BaseModel):
    """MongoDB document for cached preprocessed datasets."""
    dataset_hash: str = Field(..., alias="_id")
    dataset_id: str
    X_train: Optional[List[List[float]]] = None
    y_train: Optional[List[float]] = None
    X_test: Optional[List[List[float]]] = None
    y_test: Optional[List[float]] = None
    X: Optional[List[List[float]]] = None
    y: Optional[List[float]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class PipelineDocument(BaseModel):
    """MongoDB document for saved user pipelines."""
    pipeline_id: str = Field(..., alias="_id")
    user_id: str
    filename: str  # Format: "dataset_name_YYYYMMDD_HHMMSS"
    
    # Pipeline structure
    nodes: List[Dict[str, Any]]  # ReactFlow nodes array
    edges: List[Dict[str, Any]]  # ReactFlow edges array
    
    # Execution context
    job_id: Optional[str] = None  # Reference to the completed training job (may be absent for saved drafts)
    payload: Dict[str, Any]  # Original job payload (model config, training config, dataset info)
    result: Optional[Dict[str, Any]] = None  # Training results (loss, metrics, etc.)
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


# =====================================================================
# CIRCUIT EXPORT/IMPORT SCHEMAS
# =====================================================================

class CircuitMetadata(BaseModel):
    """Comprehensive metadata for circuit reproducibility."""
    export_timestamp: datetime = Field(default_factory=datetime.utcnow)
    circuit_id: str
    job_id: str
    user_id: str
    pipeline_name: str
    
    # System versioning for reproducibility
    system_version: str = "1.0.0"  # QML Simulator version
    algorithm_versions: Dict[str, str] = {
        "feature_map_builder": "1.0.0",
        "ansatz_builder": "1.0.0",
        "optimizer": "1.0.0",
        "simulator": "1.0.0",
    }
    
    # Random seed information for reproducibility
    random_seeds: Optional[Dict[str, int]] = None
    
    # Dataset information
    dataset_config: Optional[Dict[str, Any]] = None
    feature_vector: Optional[List[float]] = None
    feature_columns: Optional[List[str]] = None
    label_column: Optional[str] = None
    
    # Model configuration
    feature_map_type: str
    ansatz_type: str
    ansatz_layers: int
    entanglement: str
    
    # Training configuration
    optimizer_name: str
    learning_rate: float
    epsilon: float
    max_epochs: int
    
    # Circuit statistics
    n_qubits: int
    total_gates: int
    circuit_depth: int
    
    class Config:
        populate_by_name = True


class CircuitStructure(BaseModel):
    """Full circuit structure for serialization."""
    name: str
    qubits: List[Dict[str, Any]]
    classical_registers: List[Dict[str, Any]]
    components: List[Dict[str, Any]]  # Gates, measurements, etc.
    connections: Optional[List[Dict[str, Any]]] = None


class TrainedParameters(BaseModel):
    """Trained model parameters and training history."""
    parameters: Dict[str, float]  # Final trained parameters
    training_config: Dict[str, Any]
    training_history: Dict[str, Any]  # Loss curve, metrics, etc.
    is_trained: bool = True


class ExecutionResults(BaseModel):
    """Results from circuit execution."""
    statevector: Optional[List[Dict[str, float]]] = None  # {re, im} format
    measurement_results: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    simulation_metrics: Optional[Dict[str, Any]] = None


class CircuitExport(BaseModel):
    """Complete circuit export with all metadata for JSON serialization."""
    metadata: CircuitMetadata
    circuit_structure: CircuitStructure
    trained_parameters: Optional[TrainedParameters] = None
    execution_results: Optional[ExecutionResults] = None
    
    # Alternative formats
    circuit_ascii: Optional[str] = None
    circuit_qasm3: Optional[str] = None
    
    # Export metadata
    export_version: str = "1.0"
    export_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class CircuitExportDocument(BaseModel):
    """MongoDB document for storing circuit exports."""
    export_id: str = Field(..., alias="_id")
    user_id: str
    job_id: str
    circuit_data: CircuitExport
    
    # For easy retrieval
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class CircuitImportRequest(BaseModel):
    """Request schema for importing a circuit from JSON."""
    circuit_json: str  # JSON string of circuit export
    override_params: Optional[Dict[str, Any]] = None  # Allow overriding some params


class CircuitSyncRequest(BaseModel):
    """Request to sync and validate circuit from frontend."""
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    payload: Dict[str, Any]

