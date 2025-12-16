import sys
sys.path.append(r"D:\Files\simulator_final_v7\QML_Simulator\dev\QML_Simulator\qmlroot")

import os
import asyncio
import logging
import uuid
import json
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, Header, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Literal, Optional

from app.auth import create_access_token, decode_access_token, extract_token_from_header, verify_password
from app.user_models import UserRegisterRequest, UserLoginRequest, TokenResponse, UserResponse
from app.user_repository import UserRepository

from app.qml_adapter import (
    load_dataset,
    run_training_loop,
    compute_metrics,
    generate_plots,
)
from qml.qmlcir.binding import build_full_model_circuit
from app.qasm_validator import validate_qasm3
from app.csv_handler import preview_csv, load_and_preprocess
from app.config import get_settings, configure_logging
from app.db import connect_to_mongo, close_mongo_connection, get_database
from app.repository import RepositoryFactory
from app.mongo_models import JobStatus

import numpy as np

from fastapi.staticfiles import StaticFiles
from fastapi import UploadFile, File

# Initialize settings and logging
settings = get_settings()
logger = configure_logging(settings)
logger = logging.getLogger("qml_backend")

# Create data folder if it doesn't exist
DATA_FOLDER = Path(settings.data_folder).resolve()
DATA_FOLDER.mkdir(exist_ok=True)
PLOTS_FOLDER = Path(settings.plots_folder).resolve()
PLOTS_FOLDER.mkdir(exist_ok=True)

print(f"[DEBUG] DATA_FOLDER set to: {DATA_FOLDER}")
print(f"[DEBUG] PLOTS_FOLDER set to: {PLOTS_FOLDER}")

# Global instances
_db = None
_repository_factory = None
_user_repository = None


async def _init_db():
    """Initialize MongoDB connection on startup."""
    global _db, _repository_factory, _user_repository
    try:
        _db = await connect_to_mongo(settings.mongodb_uri, settings.mongodb_db_name)
        _repository_factory = RepositoryFactory(_db)
        _user_repository = UserRepository(_db)
        logger.info("Database initialization complete")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise


async def _close_db():
    """Close MongoDB connection on shutdown."""
    await close_mongo_connection()
    logger.info("Database connection closed")


def get_repository_factory() -> RepositoryFactory:
    """Get repository factory instance."""
    if _repository_factory is None:
        raise RuntimeError("Database not initialized")
    return _repository_factory


def get_user_repository() -> UserRepository:
    """Get user repository instance."""
    if _user_repository is None:
        raise RuntimeError("Database not initialized")
    return _user_repository


async def get_current_user(authorization: Optional[str] = Header(None)):
    """Dependency to extract and validate current user from JWT token."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    token = extract_token_from_header(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_repo = get_user_repository()
    user = await user_repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user




def to_py(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    if isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    if isinstance(obj, dict):
        return {k: to_py(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_py(v) for v in obj]
    return obj


app = FastAPI(title="QML Simulator Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/plots", StaticFiles(directory="plots"), name="plots")


# ===================================================================
# AUTHENTICATION ENDPOINTS
# ===================================================================

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(req: UserRegisterRequest):
    """Register a new user."""
    user_repo = get_user_repository()
    
    # Check if user already exists
    if await user_repo.user_exists(req.username, req.email):
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    user_id = uuid.uuid4().hex
    try:
        await user_repo.create_user(user_id, req.username, req.email, req.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Create token
    token = create_access_token({"sub": user_id, "username": req.username})
    
    user = await user_repo.get_user_by_id(user_id)
    user_response = UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        created_at=user.created_at,
    )
    
    return TokenResponse(access_token=token, user=user_response)


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(req: UserLoginRequest):
    """Login user and return JWT token."""
    user_repo = get_user_repository()
    
    user = await user_repo.get_user_by_username(req.username)
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    # Create token
    token = create_access_token({"sub": user.user_id, "username": user.username})
    
    user_response = UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        created_at=user.created_at,
    )
    
    return TokenResponse(access_token=token, user=user_response)


@app.get("/api/auth/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    """Get current authenticated user info."""
    return UserResponse(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        created_at=current_user.created_at,
    )


@app.get("/api/auth/stats")
async def get_user_stats(current_user = Depends(get_current_user)):
    """Get user account statistics: pipeline runs, experiments, and datasets."""
    repo_factory = get_repository_factory()
    
    try:
        # Count pipelines (saved pipeline runs)
        pipeline_count = await repo_factory.pipelines.count_user_pipelines(current_user.user_id)
        
        # Count completed jobs/experiments
        completed_jobs_count = await repo_factory.jobs.count_completed_jobs(current_user.user_id)
        
        # Count unique datasets used by the user
        # Get all pipelines for this user and count unique dataset IDs
        user_pipelines = await repo_factory.pipelines.list_user_pipelines(
            user_id=current_user.user_id,
            limit=1000  # Reasonable limit for counting datasets
        )
        unique_datasets = set()
        for pipeline in user_pipelines:
            try:
                if pipeline.payload and isinstance(pipeline.payload, dict):
                    dataset_info = pipeline.payload.get("dataset", {})
                    # Use filename, csv_path, or source as dataset identifier
                    dataset_id = (
                        dataset_info.get("filename") or
                        dataset_info.get("csv_path") or
                        dataset_info.get("source") or
                        "unknown"
                    )
                    # Normalize: extract just filename if full path
                    if dataset_id and ('\\' in dataset_id or '/' in dataset_id):
                        dataset_id = Path(dataset_id).name
                    unique_datasets.add(dataset_id)
            except Exception as e:
                logger.warning(f"Error processing pipeline {pipeline.pipeline_id} for dataset count: {str(e)}")
                continue
        
        dataset_count = len(unique_datasets)
        
        return {
            "status": "success",
            "stats": {
                "pipeline_runs": pipeline_count,
                "experiments": completed_jobs_count,
                "datasets": dataset_count,
            }
        }
    except Exception as e:
        logger.error(f"Error getting stats for user {current_user.user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    await _init_db()


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on application shutdown."""
    await _close_db()

class DatasetConfig(BaseModel):
    source: str
    # CSV-specific fields
    csv_path: str | None = None  # Full path OR just filename
    filename: str | None = None  # If just filename, will be looked up in data folder
    feature_columns: list[str] | None = None
    label_column: str | None = None
    # Preprocessing
    preprocessing: dict | None = None  # {"method": "minmax", "test_split": 0.2}


class ModelConfig(BaseModel):
    fm_type: str
    ansatz_type: str
    layers: int
    entanglement: Literal["linear", "circular", "full", "none", "pairwise"] = "linear"


class TrainingConfig(BaseModel):
    optimizer: str
    epochs: int = 20
    lr: float = 0.1
    epsilon: float = 0.05


class PipelinePayload(BaseModel):
    dataset: DatasetConfig
    model: ModelConfig
    training: TrainingConfig
    nodes: Optional[list[Dict[str, Any]]] = None  # ReactFlow nodes array
    edges: Optional[list[Dict[str, Any]]] = None  # ReactFlow edges array


@app.get("/health")
def health():
    return {
        "status": "ok",
        "data_folder": str(DATA_FOLDER),
        "data_folder_exists": DATA_FOLDER.exists(),
        "csv_files_count": len(list(DATA_FOLDER.glob("*.csv"))) if DATA_FOLDER.exists() else 0,
    }


@app.post("/api/preview-csv-upload")
async def preview_csv_upload(file: UploadFile = File(...), top_k: int = 5):
    """
    Preview a CSV file uploaded from frontend.
    Save it temporarily and return preview.
    """
    try:
        import tempfile
        import shutil
        
        # Create temp directory for uploaded file
        temp_dir = Path(tempfile.gettempdir()) / "qml_csv_uploads"
        temp_dir.mkdir(exist_ok=True)
        
        # Save uploaded file temporarily
        temp_path = temp_dir / file.filename
        
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        print(f"[DEBUG] Uploaded file saved to: {temp_path}")
        
        # Get preview
        preview = preview_csv(str(temp_path), top_k=top_k)
        preview["temp_path"] = str(temp_path)  # Return path so frontend can use it
        
        return {
            "status": "success",
            "data": preview,
        }
    except Exception as e:
        print(f"[ERROR] Exception in preview_csv_upload: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/list-csv-files")
def list_csv_files():
    """
    List all CSV files in the data folder.
    Frontend can use this to populate a dropdown.
    """
    try:
        print(f"[DEBUG] Listing CSV files from: {DATA_FOLDER}")
        print(f"[DEBUG] Folder exists: {DATA_FOLDER.exists()}")
        
        if not DATA_FOLDER.exists():
            print(f"[ERROR] Data folder does not exist: {DATA_FOLDER}")
            return {
                "status": "error",
                "data_folder": str(DATA_FOLDER),
                "files": [],
                "error": "Data folder does not exist",
            }
        
        csv_files = list(DATA_FOLDER.glob("*.csv"))
        print(f"[DEBUG] Found {len(csv_files)} CSV files")
        
        file_list = [
            {
                "name": f.name,
                "path": str(f),
                "size": f.stat().st_size,
            }
            for f in sorted(csv_files)
        ]
        
        print(f"[DEBUG] Returning files: {[f['name'] for f in file_list]}")
        
        return {
            "status": "success",
            "data_folder": str(DATA_FOLDER),
            "files": file_list,
        }
    except Exception as e:
        print(f"[ERROR] Exception in list_csv_files: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preview-csv")
def preview_csv_endpoint(csv_path: str = None, filename: str = None, top_k: int = 5):
    """
    Preview a CSV file: return columns, dtypes, and top-k rows.
    
    Query params:
    - csv_path: full path to CSV file (for absolute paths)
    - filename: just the filename (will look in data folder)
    - top_k: number of rows to preview (default 5)
    """
    try:
        # Determine actual path
        if filename:
            actual_path = DATA_FOLDER / filename
        elif csv_path:
            actual_path = Path(csv_path)
        else:
            raise ValueError("Either csv_path or filename must be provided")
        
        # Security check: ensure path is within data folder (if using filename)
        if filename and not str(actual_path).startswith(str(DATA_FOLDER)):
            raise ValueError("Invalid file path")
        
        preview = preview_csv(str(actual_path), top_k=top_k)
        return {
            "status": "success",
            "data": preview,
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/run-pipeline")
async def run_pipeline_async(payload: PipelinePayload, current_user = Depends(get_current_user)):
    """
    Start training as an async job. Returns job_id and status URL.
    The actual training happens in the background.
    Requires authentication.
    """
    job_id = uuid.uuid4().hex
    repo_factory = get_repository_factory()
    
    try:
        # Create job document in MongoDB with QUEUED status
        payload_dict = payload.model_dump() if hasattr(payload, 'model_dump') else payload.dict()
        # Log payload for debugging dataset selection issues
        try:
            logger.info(f"Run pipeline request received by user {current_user.username}. job_id={job_id}, dataset={payload_dict.get('dataset')}")
        except Exception:
            logger.info(f"Run pipeline request received. job_id={job_id}")
        await repo_factory.jobs.create_job(job_id, payload_dict, user_id=current_user.user_id)
        
        # Schedule the training as a background task (pass user_id for pipeline persistence)
        asyncio.create_task(_run_training_job(job_id, payload, current_user.user_id))
        
        return {
            "status": "accepted",
            "job_id": job_id,
            "status_url": f"/api/job/{job_id}",
        }
    except Exception as e:
        logger.error(f"Failed to queue job {job_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


async def _run_training_job(job_id: str, payload: PipelinePayload, user_id: str):
    """Background training job executor."""
    repo_factory = get_repository_factory()
    start_time = datetime.utcnow()
    
    try:
        # Update job status to RUNNING
        await repo_factory.jobs.update_job_status(job_id, JobStatus.RUNNING)
        logger.info(f"Job {job_id}: started training")
        
        # 1. Load dataset
        try:
            dataset_config = payload.dataset.dict() if hasattr(payload.dataset, 'dict') else payload.dataset.model_dump()
        except Exception:
            dataset_config = getattr(payload, 'dataset', {})
        logger.info(f"Job {job_id}: loading dataset with config: {dataset_config}")
        dataset = load_dataset(dataset_config)
        
        if "X_train" in dataset:
            X = dataset["X_train"]
            y = dataset["y_train"]
        else:
            X = dataset["X"]
            y = dataset["y"]
        
        # 2. Model configs
        fm_type = payload.model.fm_type
        ansatz_type = payload.model.ansatz_type
        n_layers = payload.model.layers
        fm_entanglement = payload.model.entanglement
        
        # Prepare ansatz config (for TwoLocal)
        ansatz_config = {
            "rotation_gates": getattr(payload.model, "rotation_gates", None),
            "entanglement_gate": getattr(payload.model, "entanglement_gate", None),
            "entanglement_pattern": getattr(payload.model, "entanglement_pattern", None),
        }
        
        # Validate entanglement
        allowed_ent = {"linear", "circular", "full", "none", "pairwise"}
        if fm_entanglement not in allowed_ent:
            raise ValueError(f"Invalid entanglement: {fm_entanglement}")
        
        # 3. Training configs
        method = "finite_diff" if payload.training.optimizer == "finite_diff" else "spsa"
        epochs = payload.training.epochs
        lr = payload.training.lr
        eps = payload.training.epsilon
        
        # Update progress
        await repo_factory.jobs.update_job_progress(job_id, 10)
        
        # 4. Train
        logger.info(f"Job {job_id}: starting training loop")
        result = run_training_loop(
            X=X,
            y=y,
            fm_type=fm_type,
            ansatz_type=ansatz_type,
            n_layers=n_layers,
            method=method,
            n_epochs=epochs,
            lr=lr,
            eps=eps,
            verbose=False,
            fm_entanglement=fm_entanglement,
            ansatz_config=ansatz_config
        )
        
        await repo_factory.jobs.update_job_progress(job_id, 70)
        
        # 5. Compute metrics
        labels = result.get("labels", y)
        preds_prob1 = result.get("preds_prob1", [])
        
        metrics = compute_metrics(labels, preds_prob1)
        
        await repo_factory.jobs.update_job_progress(job_id, 85)
        
        # 6. Save plots
        plots = generate_plots(
            result,
            plot_config={
                "output_dir": "plots",
                "prefix": f"job_{job_id}",
                "plot_loss": True,
                "plot_confusion": True,
                "plot_boundary": False,
            },
        )
        
        # Save result to MongoDB
        training_duration = (datetime.utcnow() - start_time).total_seconds()

        # Ensure model/config dicts use the Pydantic v2 API if available
        model_cfg = payload.model.model_dump() if hasattr(payload.model, 'model_dump') else payload.model.dict()
        training_cfg = payload.training.model_dump() if hasattr(payload.training, 'model_dump') else payload.training.dict()

        result_data = {
            "model_config": payload.model.dict() if hasattr(payload.model, 'dict') else payload.model.model_dump(),
            "training_config": payload.training.dict() if hasattr(payload.training, 'dict') else payload.training.model_dump(),
            "loss_history": to_py(result.get("loss_history", [])),
            "preds": to_py(result.get("preds_prob1", [])),
            "labels": to_py(result.get("labels", [])),
            "final_params": to_py(result.get("final_params")),
            "metrics": metrics,
            "performance": to_py(result.get("performance")),
            "circuit_summary": to_py(result.get("circuit_summary")),
            # state_summary may be a list or dict depending on simulator; keep as-is (converted to plain python types)
            "state_summary": to_py(result.get("state_summary")),
            "simulator_metrics": to_py(result.get("simulator_metrics")),
            "circuit_ascii": result.get("circuit_ascii"),
            "plots": plots,
            "training_duration_seconds": training_duration,
        }
        
        # Save to results collection
        # Derive a safe dataset_id string: prefer filename, else use csv_path basename, else source, else 'unknown'
        dataset_id = None
        try:
            dataset_config = payload.dataset.dict() if hasattr(payload.dataset, 'dict') else payload.dataset.model_dump()
            dataset_id = dataset_config.get('filename') or dataset_config.get('csv_path') or dataset_config.get('source')
            if dataset_id and ('\\' in dataset_id or '/' in dataset_id):
                dataset_id = Path(dataset_id).name
        except Exception as e:
            logger.warning(f"Failed to extract dataset_id from payload: {str(e)}")
            dataset_id = None

        if not dataset_id:
            dataset_id = "unknown"

        await repo_factory.results.save_result(job_id, dataset_id, result_data)
        
        # Capture circuit metadata for reproducibility and export
        try:
            # Build comprehensive metadata dictionary
            circuit_metadata = {
                "export_timestamp": datetime.utcnow().isoformat() + "Z",
                "circuit_id": job_id,
                "job_id": job_id,
                "user_id": user_id,
                "pipeline_name": dataset_id,
                "system_version": "1.0",
                "algorithm_versions": {
                    "feature_map": fm_type,
                    "ansatz": ansatz_type,
                    "optimizer": payload.training.optimizer,
                    "simulator": "qiskit_aer"
                },
                "random_seeds": to_py(result.get("random_seeds", {})),
                "dataset_config": {
                    "filename": dataset_id,
                    "source": dataset_config.get("source", ""),
                    "train_size": dataset_config.get("train_size", 0.8),
                    "feature_columns": dataset_config.get("feature_columns", []),
                    "label_column": dataset_config.get("label_column", "")
                },
                "feature_map_config": {
                    "type": fm_type,
                    "entanglement": fm_entanglement,
                    "layers": 1
                },
                "ansatz_config": {
                    "type": ansatz_type,
                    "layers": n_layers,
                    "entanglement": fm_entanglement
                },
                "optimizer_config": {
                    "name": payload.training.optimizer,
                    "learning_rate": lr,
                    "epsilon": eps,
                    "max_epochs": epochs
                },
                "circuit_stats": {
                    "n_qubits": to_py(result.get("n_qubits", 0)),
                    "circuit_depth": to_py(result.get("circuit_depth", 0)),
                    "total_gates": to_py(result.get("total_gates", 0)),
                    "cx_gates": to_py(result.get("cx_gates", 0))
                },
                "training_stats": {
                    "initial_loss": to_py(result.get("initial_loss")),
                    "final_loss": to_py(result.get("final_loss")),
                    "epochs_run": len(to_py(result.get("loss_history", []))),
                    "training_duration_seconds": training_duration
                }
            }
            
            # Create circuit JSON export with circuit structure and results
            circuit_export = {
                "circuit_id": job_id,
                "name": f"circuit_{job_id}",
                "circuit_ascii": result.get("circuit_ascii", ""),
                "circuit_qasm3": result.get("circuit_qasm3", ""),
                "metadata": circuit_metadata,
                "circuit_structure": {
                    "n_qubits": to_py(result.get("n_qubits", 0)),
                    "circuit_depth": to_py(result.get("circuit_depth", 0)),
                    "components": to_py(result.get("circuit_summary", {}))
                },
                "trained_parameters": {
                    "parameters": to_py(result.get("final_params", {})),
                    "training_history": {
                        "initial_loss": to_py(result.get("initial_loss")),
                        "final_loss": to_py(result.get("final_loss")),
                        "loss_curve": to_py(result.get("loss_history", []))
                    },
                    "is_trained": True
                },
                "execution_results": {
                    "metrics": to_py(metrics),
                    "performance": to_py(result.get("performance", {})),
                    "simulation_metrics": to_py(result.get("simulator_metrics", {}))
                },
                "export_timestamp": datetime.utcnow().isoformat() + "Z",
                "export_version": "1.0"
            }
            
            # Convert circuit export to JSON string
            circuit_json = json.dumps(circuit_export, default=str)
            
            # Update results document with circuit data
            circuit_update_success = await repo_factory.results.update_circuit_data(
                job_id,
                circuit_json,
                circuit_metadata
            )
            
            if circuit_update_success:
                logger.info(f"Job {job_id}: captured circuit metadata and JSON export")
            else:
                logger.warning(f"Job {job_id}: failed to update circuit data in results document")
                
        except Exception as e:
            logger.warning(f"Job {job_id}: failed to capture circuit metadata: {str(e)}")
        
        # Mark job as completed
        await repo_factory.jobs.update_job_status(
            job_id,
            JobStatus.COMPLETED,
            progress=100
        )
        
        # Save pipeline snapshot for user
        try:
            # Generate filename: dataset_name_YYYYMMDD_HHMMSS
            now = datetime.utcnow()
            timestamp = now.strftime("%Y%m%d_%H%M%S")
            dataset_name = dataset_id if dataset_id != "unknown" else "pipeline"
            filename = f"{dataset_name}_{timestamp}"
            
            # Create pipeline ID
            pipeline_id = uuid.uuid4().hex
            
            # Prepare payload dict for storage - ensure dataset info is preserved
            payload_dict = payload.model_dump() if hasattr(payload, 'model_dump') else payload.dict()
            
            # Debug: Log complete payload before storage
            logger.info(f"Job {job_id}: Complete payload before storage:")
            logger.info(f"  dataset config: {payload_dict.get('dataset')}")
            logger.info(f"  model config: {payload_dict.get('model')}")
            logger.info(f"  training config: {payload_dict.get('training')}")
            
            # Ensure dataset information is properly stored
            if payload_dict and 'dataset' in payload_dict:
                # Make sure dataset is a dict (not a nested object)
                if not isinstance(payload_dict['dataset'], dict):
                    if hasattr(payload_dict['dataset'], 'model_dump'):
                        payload_dict['dataset'] = payload_dict['dataset'].model_dump()
                    elif hasattr(payload_dict['dataset'], 'dict'):
                        payload_dict['dataset'] = payload_dict['dataset'].dict()
                    elif hasattr(payload_dict['dataset'], '__dict__'):
                        payload_dict['dataset'] = payload_dict['dataset'].__dict__
            
            # Log final dataset after processing
            logger.info(f"Job {job_id}: Final dataset config in payload: {payload_dict.get('dataset')}")
            
            # Save pipeline snapshot
            await repo_factory.pipelines.save_pipeline(
                pipeline_id=pipeline_id,
                user_id=user_id,
                filename=filename,
                nodes=payload.nodes or [],
                edges=payload.edges or [],
                job_id=job_id,
                payload=payload_dict,
                result=result_data
            )
            logger.info(f"Job {job_id}: saved pipeline snapshot {pipeline_id} for user {user_id}")
        except Exception as e:
            logger.error(f"Job {job_id}: failed to save pipeline snapshot: {str(e)}")
        
        logger.info(f"Job {job_id}: completed successfully in {training_duration:.2f}s")
        
    except Exception as e:
        logger.exception(f"Job {job_id}: failed with error: {str(e)}")
        await repo_factory.jobs.update_job_status(
            job_id,
            JobStatus.FAILED,
            error=str(e)
        )


@app.get("/api/job/{job_id}")
async def get_job(job_id: str, current_user = Depends(get_current_user)):
    """Retrieve job status and result. Requires authentication."""
    repo_factory = get_repository_factory()
    
    try:
        job = await repo_factory.jobs.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        result = None
        if job.status == JobStatus.COMPLETED:
            result_doc = await repo_factory.results.get_result(job_id)
            if result_doc:
                # Serialize result properly, converting Pydantic models to dicts
                result = {
                    k: v.model_dump(by_alias=True) if hasattr(v, 'model_dump') else v
                    for k, v in result_doc.model_dump(by_alias=True).items()
                }
                # Debug: log the result keys so frontend mismatches are easier to spot
                try:
                    logger.debug(f"GET /api/job/{job_id} - result keys: {list(result.keys())}")
                except Exception:
                    logger.debug(f"GET /api/job/{job_id} - result available (unable to list keys)")
        
        return {
            "status": "success",
            "job": {
                "job_id": job.job_id,
                "status": job.status.value,
                "progress": job.progress,
                "created_at": job.created_at.isoformat() if hasattr(job.created_at, 'isoformat') else str(job.created_at),
                "started_at": job.started_at.isoformat() if job.started_at and hasattr(job.started_at, 'isoformat') else str(job.started_at) if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at and hasattr(job.completed_at, 'isoformat') else str(job.completed_at) if job.completed_at else None,
                "error": job.error,
            },
            "result": result,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving job {job_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/result/{job_id}")
async def get_result_only(job_id: str):
    """Return only the saved training result document for debugging."""
    repo_factory = get_repository_factory()
    try:
        result_doc = await repo_factory.results.get_result(job_id)
        if not result_doc:
            raise HTTPException(status_code=404, detail=f"Result for job {job_id} not found")
        # Return the raw model dump (alias fields applied)
        return {
            "status": "success",
            "result": result_doc.model_dump(by_alias=True)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving result for {job_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/jobs")
async def list_jobs(status: Optional[str] = None, limit: int = 50, skip: int = 0):
    """List jobs with optional status filter."""
    repo_factory = get_repository_factory()
    
    try:
        job_status = None
        if status:
            try:
                job_status = JobStatus(status)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        jobs = await repo_factory.jobs.list_jobs(status=job_status, limit=limit, skip=skip)
        
        return {
            "status": "success",
            "jobs": [
                {
                    "job_id": job.job_id,
                    "status": job.status.value,
                    "progress": job.progress,
                    "created_at": job.created_at,
                    "completed_at": job.completed_at,
                }
                for job in jobs
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/pipelines")
async def list_user_pipelines(limit: int = 50, skip: int = 0, current_user = Depends(get_current_user)):
    """List all saved pipelines for the current user. Requires authentication."""
    repo_factory = get_repository_factory()
    
    try:
        pipelines = await repo_factory.pipelines.list_user_pipelines(
            user_id=current_user.user_id,
            limit=limit,
            skip=skip
        )
        
        logger.info(f"Listing {len(pipelines)} pipelines for user {current_user.user_id}")
        
        result_pipelines = []
        for p in pipelines:
            logger.info(f"Pipeline {p.pipeline_id}: payload type={type(p.payload)}, dataset={p.payload.get('dataset') if isinstance(p.payload, dict) else 'N/A'}")
            result_pipelines.append({
                "pipeline_id": p.pipeline_id,
                "filename": p.filename,
                "created_at": p.created_at.isoformat() if hasattr(p.created_at, 'isoformat') else str(p.created_at),
                "job_id": p.job_id,
                "payload": p.payload,  # Include payload so frontend can extract dataset name
                "nodes": p.nodes,
                "edges": p.edges,
            })
        
        return {
            "status": "success",
            "pipelines": result_pipelines,
        }
    except Exception as e:
        logger.error(f"Error listing pipelines for user {current_user.user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/pipelines/{pipeline_id}")
async def get_user_pipeline(pipeline_id: str, current_user = Depends(get_current_user)):
    """Retrieve a saved pipeline by ID. Requires authentication. User can only access their own pipelines."""
    repo_factory = get_repository_factory()
    
    try:
        pipeline = await repo_factory.pipelines.get_pipeline(pipeline_id)
        if not pipeline:
            raise HTTPException(status_code=404, detail=f"Pipeline {pipeline_id} not found")
        
        # Verify ownership
        if pipeline.user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to access this pipeline")
        
        return {
            "status": "success",
            "pipeline": {
                "pipeline_id": pipeline.pipeline_id,
                "filename": pipeline.filename,
                "nodes": pipeline.nodes,
                "edges": pipeline.edges,
                "payload": pipeline.payload,
                "result": pipeline.result,
                "created_at": pipeline.created_at.isoformat() if hasattr(pipeline.created_at, 'isoformat') else str(pipeline.created_at),
                "job_id": pipeline.job_id,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving pipeline {pipeline_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.delete("/api/pipelines/{pipeline_id}")
async def delete_user_pipeline(pipeline_id: str, current_user = Depends(get_current_user)):
    """Delete a saved pipeline. Requires authentication. User can only delete their own pipelines."""
    repo_factory = get_repository_factory()
    
    try:
        pipeline = await repo_factory.pipelines.get_pipeline(pipeline_id)
        if not pipeline:
            raise HTTPException(status_code=404, detail=f"Pipeline {pipeline_id} not found")
        
        # Verify ownership
        if pipeline.user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to delete this pipeline")
        
        success = await repo_factory.pipelines.delete_pipeline(pipeline_id)
        if success:
            return {"status": "success", "message": f"Pipeline {pipeline_id} deleted"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete pipeline")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting pipeline {pipeline_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/pipelines/save-version")
async def save_pipeline_version(
    body: dict = Body(...),
    current_user = Depends(get_current_user)
):
    """Save edited pipeline as a new version (v1, v2, ...). Requires authentication."""
    repo_factory = get_repository_factory()
    
    try:
        # Expecting JSON body: { pipeline_name, nodes, edges, payload }
        pipeline_name = body.get('pipeline_name')
        nodes = body.get('nodes', [])
        edges = body.get('edges', [])
        payload = body.get('payload', {})

        if not pipeline_name:
            raise HTTPException(status_code=422, detail="pipeline_name is required")
        # Get all existing versions of this pipeline
        existing_pipelines = await repo_factory.pipelines.list_user_pipelines(
            user_id=current_user.user_id,
            limit=1000,
            skip=0
        )
        
        # Count versions with same base name
        base_name = pipeline_name.replace("_v1", "").replace("_v2", "").replace("_v3", "").replace("_v4", "").replace("_v5", "")
        version_count = 0
        for p in existing_pipelines:
            if p.filename.startswith(base_name):
                version_count += 1
        
        # Create new version name
        new_version = version_count + 1
        new_filename = f"{base_name}_v{new_version}"
        new_pipeline_id = uuid.uuid4().hex
        
        # Save as new pipeline
        await repo_factory.pipelines.save_pipeline(
            pipeline_id=new_pipeline_id,
            user_id=current_user.user_id,
            filename=new_filename,
            nodes=nodes or [],
            edges=edges or [],
            job_id=None,
            payload=payload,
            result=None
        )
        
        logger.info(f"Saved pipeline version: {new_filename} (ID: {new_pipeline_id}) for user {current_user.user_id}")
        
        return {
            "status": "success",
            "pipeline_id": new_pipeline_id,
            "filename": new_filename,
            "version": f"v{new_version}",
            "message": f"Pipeline saved as {new_filename}"
        }
    except Exception as e:
        logger.error(f"Error saving pipeline version: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save pipeline version: {str(e)}")


# =====================================================================
# CIRCUIT EXPORT/IMPORT ENDPOINTS
# =====================================================================

@app.get("/api/circuit/{job_id}/export")
async def export_circuit(job_id: str, current_user = Depends(get_current_user)):
    """
    Export a circuit from a completed job as JSON with full metadata.
    Enables reproducibility and sharing of circuits.
    """
    repo_factory = get_repository_factory()
    
    try:
        import uuid as uuid_module
        
        # Get job and result
        job = await repo_factory.jobs.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        if job.status != JobStatus.COMPLETED:
            raise HTTPException(status_code=400, detail=f"Job {job_id} is not completed. Current status: {job.status.value}")
        
        result_doc = await repo_factory.results.get_result(job_id)
        if not result_doc:
            raise HTTPException(status_code=404, detail=f"No results found for job {job_id}")
        
        # Check ownership
        if job.user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to export this circuit")
        
        # Build circuit export metadata
        # Convert payload to dict if it's a Pydantic model
        if hasattr(job.payload, 'model_dump'):
            payload = job.payload.model_dump()
        elif hasattr(job.payload, 'dict'):
            payload = job.payload.dict()
        else:
            payload = job.payload if isinstance(job.payload, dict) else {}
        
        model_cfg = payload.get("model", {})
        training_cfg = payload.get("training", {})
        dataset_cfg = payload.get("dataset", {})
        
        export_id = uuid_module.uuid4().hex
        export_timestamp = datetime.utcnow().isoformat() + "Z"
        
        circuit_metadata = {
            "export_id": export_id,
            "export_timestamp": export_timestamp,
            "circuit_id": f"circuit_{job_id}",
            "job_id": job_id,
            "user_id": current_user.user_id,
            "pipeline_name": f"Exported_{job_id}",
            "system_version": "1.0.0",
            "algorithm_versions": {
                "feature_map_builder": "1.0.0",
                "ansatz_builder": "1.0.0",
                "optimizer": training_cfg.get("optimizer", "unknown"),
                "simulator": "1.0.0",
            },
            "random_seeds": {
                "numpy": 42,  # Default seed
                "parameters_init": 42,
            },
            "dataset_config": dataset_cfg,
            "feature_columns": dataset_cfg.get("feature_columns"),
            "label_column": dataset_cfg.get("label_column"),
            "feature_map_type": model_cfg.get("fm_type", "unknown"),
            "ansatz_type": model_cfg.get("ansatz_type", "unknown"),
            "ansatz_layers": model_cfg.get("layers", 2),
            "entanglement": model_cfg.get("entanglement", "linear"),
            # Angle Encoding specific fields
            "angle_rotation": model_cfg.get("rotation"),
            "angle_n_qubits": model_cfg.get("n_qubits"),
            # TwoLocal specific fields
            "twolocal_rotation_gates": model_cfg.get("rotation_gates"),
            "twolocal_entanglement_gate": model_cfg.get("entanglement_gate"),
            "twolocal_entanglement_pattern": model_cfg.get("entanglement_pattern"),
            "optimizer_name": training_cfg.get("optimizer", "unknown"),
            "learning_rate": training_cfg.get("lr", 0.1),
            "epsilon": training_cfg.get("epsilon", 0.05),
            "max_epochs": training_cfg.get("epochs", 20),
            "n_qubits": result_doc.circuit_summary.get("num_qubits", "unknown") if result_doc.circuit_summary else "unknown",
            "total_gates": result_doc.circuit_summary.get("num_gates", "unknown") if result_doc.circuit_summary else "unknown",
            "circuit_depth": result_doc.circuit_summary.get("depth", "unknown") if result_doc.circuit_summary else "unknown",
        }
        
        trained_parameters = {
            "is_trained": True,
            "parameters": result_doc.final_params or {},
            "training_config": {
                "optimizer": training_cfg.get("optimizer"),
                "epochs": training_cfg.get("epochs"),
                "learning_rate": training_cfg.get("lr"),
                "epsilon": training_cfg.get("epsilon"),
            },
            "training_history": {
                "initial_loss": result_doc.loss_history[0] if result_doc.loss_history else None,
                "final_loss": result_doc.loss_history[-1] if result_doc.loss_history else None,
                "loss_curve": result_doc.loss_history or [],
            },
        }
        
        execution_results = {
            "statevector": result_doc.state_summary,
            "measurement_results": {},
            "metrics": result_doc.metrics,
            "simulation_metrics": result_doc.simulator_metrics,
        }
        
        # Build complete circuit export
        circuit_export = {
            "metadata": circuit_metadata,
            "circuit_ascii": result_doc.circuit_ascii,
            "trained_parameters": trained_parameters,
            "execution_results": execution_results,
            "export_version": "1.0",
            "export_timestamp": export_timestamp,
        }
        
        # Save export to database
        await repo_factory.circuits.save_circuit_export(
            export_id=export_id,
            user_id=current_user.user_id,
            job_id=job_id,
            circuit_data=circuit_export
        )
        
        # Also update the result document with circuit_json
        circuit_json = json.dumps(circuit_export, default=str, indent=2)
        await repo_factory.results.update_circuit_data(
            job_id=job_id,
            circuit_json=circuit_json,
            circuit_metadata=circuit_metadata
        )
        
        logger.info(f"Exported circuit from job {job_id} with export_id {export_id}")
        
        return {
            "status": "success",
            "export_id": export_id,
            "circuit_export": circuit_export,
            "download_url": f"/api/circuit/{export_id}/download",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting circuit for job {job_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to export circuit: {str(e)}")


@app.get("/api/circuit/{export_id}/download")
async def download_circuit(export_id: str, current_user = Depends(get_current_user)):
    """Download exported circuit as JSON file."""
    repo_factory = get_repository_factory()
    
    try:
        export_doc = await repo_factory.circuits.get_circuit_export(export_id)
        if not export_doc:
            raise HTTPException(status_code=404, detail=f"Circuit export {export_id} not found")
        
        # Check ownership
        if export_doc.get("user_id") != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to download this circuit")
        
        circuit_data = export_doc.get("circuit_data", {})
        circuit_json = json.dumps(circuit_data, default=str, indent=2)
        
        return {
            "status": "success",
            "circuit_json": circuit_json,
            "filename": f"circuit_{export_id}.json",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading circuit {export_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to download circuit")


@app.post("/api/circuit/{export_id}/regenerate_qasm")
async def regenerate_export_qasm(export_id: str, current_user = Depends(get_current_user)):
    """Attempt to regenerate a QASM3 representation for an existing circuit export.

    This will try to reconstruct the circuit using the original job payload and
    trained parameters (if available) and then call the circuit's `toQASM3()`
    method. If successful the export document is updated and the QASM3 text
    is returned.
    """
    repo_factory = get_repository_factory()

    try:
        export_doc = await repo_factory.circuits.get_circuit_export(export_id)
        if not export_doc:
            raise HTTPException(status_code=404, detail=f"Circuit export {export_id} not found")

        if export_doc.get("user_id") != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to regenerate this circuit")

        job_id = export_doc.get("job_id")
        if not job_id:
            raise HTTPException(status_code=400, detail="Export missing job reference; cannot reconstruct circuit")

        # Load job and result to get payload and parameters
        job = await repo_factory.jobs.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        # Normalize payload to dict
        if hasattr(job.payload, 'model_dump'):
            payload = job.payload.model_dump()
        elif hasattr(job.payload, 'dict'):
            payload = job.payload.dict()
        else:
            payload = job.payload if isinstance(job.payload, dict) else {}

        model_cfg = payload.get("model", {}) or {}
        dataset_cfg = payload.get("dataset", {}) or {}

        # Determine qubit count from export metadata or payload/result fallbacks
        circuit_data = export_doc.get("circuit_data", {}) or {}
        metadata = circuit_data.get("metadata", {}) or {}
        n_qubits = metadata.get("n_qubits") or dataset_cfg.get("n_qubits") or 0
        try:
            n_qubits = int(n_qubits)
        except Exception:
            n_qubits = 0

        if n_qubits <= 0:
            # try to infer from circuit_structure
            struct = circuit_data.get("circuit_structure", {})
            n_qubits = struct.get("n_qubits") or struct.get("n_qubits", 0) or 0

        if n_qubits <= 0:
            raise HTTPException(status_code=400, detail="Could not determine number of qubits for circuit reconstruction")

        # Build a minimal sample input (zeros) to create a representative circuit
        sample_config = {
            "type": model_cfg.get("fm_type", "ry_feature_map"),
            "n_qubits": n_qubits,
            "data": [0.0] * n_qubits,
        }

        ansatz_config = {
            "type": model_cfg.get("ansatz_type", "hea_ansatz"),
            "n_layers": model_cfg.get("layers", 2)
        }

        # Use trained parameters if available in the export
        trained_params = circuit_data.get("trained_parameters", {}).get("parameters") or {}

        # Build circuit object using existing binding
        try:
            circuit_obj, used_params = build_full_model_circuit(
                sample_config=sample_config,
                ansatz_config=ansatz_config,
                ansatz_params=trained_params,
                show_parts=False,
            )
        except Exception as e:
            logger.error(f"Failed to reconstruct circuit for export {export_id}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to reconstruct circuit: {str(e)}")

        # Attempt QASM3 export
        try:
            qasm3 = circuit_obj.toQASM3()
        except Exception as e:
            logger.error(f"Failed to generate QASM3 for export {export_id}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to generate QASM3: {str(e)}")

        # Persist QASM into the export document
        try:
            await repo_factory.circuits.collection.update_one(
                {"_id": export_id},
                {"$set": {"circuit_data.circuit_qasm3": qasm3, "updated_at": datetime.utcnow()}}
            )
        except Exception as e:
            logger.error(f"Failed to save regenerated QASM3 for export {export_id}: {str(e)}", exc_info=True)
            # still return the generated QASM even if DB update failed

        return {"status": "success", "circuit_qasm3": qasm3}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unhandled error regenerating QASM for {export_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to regenerate QASM: {str(e)}")


@app.get("/api/circuit/{export_id}/inspect")
async def inspect_export(export_id: str, current_user = Depends(get_current_user)):
    """Return the stored export document and whether the linked job exists.

    Useful for debugging missing job or missing QASM fields.
    """
    repo_factory = get_repository_factory()
    try:
        export_doc = await repo_factory.circuits.get_circuit_export(export_id)
        if not export_doc:
            raise HTTPException(status_code=404, detail=f"Circuit export {export_id} not found")

        if export_doc.get("user_id") != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to inspect this export")

        job_id = export_doc.get("job_id")
        job_exists = False
        job_doc = None
        if job_id:
            job_doc = await repo_factory.jobs.get_job(job_id)
            job_exists = job_doc is not None

        # Return export document (circuit_data) and job existence info
        return {
            "status": "success",
            "export_id": export_id,
            "job_id": job_id,
            "job_exists": job_exists,
            "job": job_doc.model_dump(by_alias=True) if job_doc else None,
            "circuit_data": export_doc.get("circuit_data")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inspecting export {export_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to inspect export: {str(e)}")


@app.get("/api/circuit/{export_id}/validate_qasm")
async def validate_export_qasm(export_id: str, current_user = Depends(get_current_user)):
    """Validate the stored QASM3 text for an export and return diagnostics."""
    repo_factory = get_repository_factory()
    try:
        export_doc = await repo_factory.circuits.get_circuit_export(export_id)
        if not export_doc:
            raise HTTPException(status_code=404, detail=f"Circuit export {export_id} not found")

        if export_doc.get("user_id") != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to validate this export")

        circuit_data = export_doc.get("circuit_data", {}) or {}
        qasm = circuit_data.get("circuit_qasm3")

        if not qasm:
            # No QASM stored
            return {"status": "success", "validated": False, "reason": "no_qasm_stored", "errors": ["No QASM3 text found for this export"]}

        result = validate_qasm3(qasm)
        return {"status": "success", "validated": result.get("valid", False), "errors": result.get("errors", []), "warnings": result.get("warnings", [])}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating QASM for export {export_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to validate QASM: {str(e)}")


@app.post("/api/circuit/import")
async def import_circuit(file: UploadFile = File(...), current_user = Depends(get_current_user)):
    """
    Import a circuit from a JSON file.
    Returns the circuit structure and configuration ready to be loaded into the pipeline builder.
    """
    try:
        # Read uploaded file
        content = await file.read()
        circuit_json = content.decode('utf-8')
        
        # Parse JSON
        circuit_data = json.loads(circuit_json)

        # Handle possible wrappers and nested formats robustly:
        # - wrapper with top-level 'circuit_export'
        # - download wrapper with top-level 'circuit_json' which is a JSON string
        # - older/alternate keys (e.g., 'circuit_metadata')

        # If top-level contains 'circuit_export', use it
        if isinstance(circuit_data, dict) and "circuit_export" in circuit_data:
            circuit_data = circuit_data["circuit_export"]

        # If top-level contains 'circuit_json' (string), try parsing inner JSON
        if isinstance(circuit_data, dict) and "circuit_json" in circuit_data and isinstance(circuit_data["circuit_json"], str):
            try:
                inner = json.loads(circuit_data["circuit_json"])
                circuit_data = inner
            except Exception:
                # keep original if inner parsing fails; we'll attempt to find metadata below
                pass

        # Recursive search for metadata container (accepts 'metadata' or 'circuit_metadata')
        def find_metadata_container(obj, depth=6, seen=None):
            if seen is None:
                seen = set()
            try:
                obj_id = id(obj)
            except Exception:
                obj_id = None
            if obj_id in seen:
                return None
            if obj_id is not None:
                seen.add(obj_id)

            if isinstance(obj, dict):
                if "metadata" in obj or "circuit_metadata" in obj:
                    return obj
                if depth <= 0:
                    return None
                for k, v in obj.items():
                    # If value is a JSON string, try parsing it and search inside
                    if isinstance(v, str):
                        try:
                            parsed_v = json.loads(v)
                            found = find_metadata_container(parsed_v, depth - 1, seen)
                            if found:
                                return found
                        except Exception:
                            pass
                    # If value is a dict or list, search recursively
                    if isinstance(v, (dict, list)):
                        found = find_metadata_container(v, depth - 1, seen)
                        if found:
                            return found
            elif isinstance(obj, list):
                if depth <= 0:
                    return None
                for item in obj:
                    found = find_metadata_container(item, depth - 1, seen)
                    if found:
                        return found
            return None

        # Try to locate the container that has metadata
        container = find_metadata_container(circuit_data)
        if container is not None:
            circuit_data = container

        # Validate structure
        if "metadata" not in circuit_data and "circuit_metadata" not in circuit_data:
            raise ValueError("Invalid circuit export: missing 'metadata'")
        
        metadata = circuit_data.get("metadata", {})
        trained_params = circuit_data.get("trained_parameters", {})
        
        # Extract circuit configuration
        circuit_config = {
            "name": metadata.get("pipeline_name", "Imported_Circuit"),
            "feature_map_type": metadata.get("feature_map_type"),
            "ansatz_type": metadata.get("ansatz_type"),
            "ansatz_layers": metadata.get("ansatz_layers"),
            "entanglement": metadata.get("entanglement"),
            "optimizer": metadata.get("optimizer_name"),
            "learning_rate": metadata.get("learning_rate"),
            "epsilon": metadata.get("epsilon"),
            "max_epochs": metadata.get("max_epochs"),
        }
        
        # Build model config for frontend
        model_config = {
            "fm_type": metadata.get("feature_map_type"),
            "ansatz_type": metadata.get("ansatz_type"),
            "layers": metadata.get("ansatz_layers", 2),
            "entanglement": metadata.get("entanglement", "linear"),
            # Angle Encoding
            "rotation": metadata.get("angle_rotation"),
            "n_qubits": metadata.get("angle_n_qubits"),
            # TwoLocal
            "rotation_gates": metadata.get("twolocal_rotation_gates"),
            "entanglement_gate": metadata.get("twolocal_entanglement_gate"),
            "entanglement_pattern": metadata.get("twolocal_entanglement_pattern"),
        }
        
        # Build training config
        training_config = {
            "optimizer": metadata.get("optimizer_name"),
            "epochs": metadata.get("max_epochs", 20),
            "lr": metadata.get("learning_rate", 0.1),
            "epsilon": metadata.get("epsilon", 0.05),
        }
        
        # Extract dataset config if available
        dataset_config = metadata.get("dataset_config", {})
        
        import_id = uuid.uuid4().hex
        
        logger.info(f"Successfully imported circuit for user {current_user.user_id}")
        
        return {
            "status": "success",
            "import_id": import_id,
            "circuit_config": circuit_config,
            "model_config": model_config,
            "training_config": training_config,
            "dataset_config": dataset_config,
            "metadata": metadata,
            "trained_parameters": trained_params,
            "message": f"Circuit imported successfully. Ready to load into pipeline builder.",
        }
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in circuit import: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid JSON file")
    except ValueError as e:
        logger.error(f"Validation error in circuit import: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid circuit export: {str(e)}")
    except Exception as e:
        logger.error(f"Error importing circuit: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to import circuit: {str(e)}")


@app.post("/api/circuit/sync")
async def sync_circuit(
    nodes: list,
    edges: list,
    payload: dict,
    current_user = Depends(get_current_user)
):
    """
    Validate and sync circuit state from frontend.
    Ensures frontend and backend have consistent circuit representation.
    """
    try:
        # Extract circuit configuration from payload
        model_cfg = payload.get("model", {})
        training_cfg = payload.get("training", {})
        
        # Count total components
        total_nodes = len(nodes)
        total_edges = len(edges)
        
        # Extract circuit stats if available
        circuit_stats = {
            "n_nodes": total_nodes,
            "n_edges": total_edges,
            "feature_map_type": model_cfg.get("fm_type"),
            "ansatz_type": model_cfg.get("ansatz_type"),
            "ansatz_layers": model_cfg.get("layers"),
            "entanglement": model_cfg.get("entanglement"),
            "optimizer": training_cfg.get("optimizer"),
        }
        
        # Validate that required nodes exist
        node_types = {node.get("type") for node in nodes}
        required_types = {"datasetNode"}  # At minimum, we need a dataset
        
        missing_types = required_types - node_types
        is_valid = len(missing_types) == 0
        
        warnings = []
        if missing_types:
            warnings.append(f"Missing required node types: {missing_types}")
        if not model_cfg.get("fm_type"):
            warnings.append("Feature map type not specified")
        if not model_cfg.get("ansatz_type"):
            warnings.append("Ansatz type not specified")
        
        logger.info(f"Circuit sync for user {current_user.user_id}: valid={is_valid}, warnings={warnings}")
        
        return {
            "status": "success",
            "is_valid": is_valid,
            "warnings": warnings,
            "circuit_stats": circuit_stats,
            "message": "Circuit validated" if is_valid else "Circuit has warnings",
        }
    except Exception as e:
        logger.error(f"Error syncing circuit: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to sync circuit: {str(e)}")


@app.get("/api/circuit/exports/list")
async def list_circuit_exports(limit: int = 50, skip: int = 0, current_user = Depends(get_current_user)):
    """List all circuit exports for the current user."""
    repo_factory = get_repository_factory()
    
    try:
        exports = await repo_factory.circuits.list_user_circuit_exports(
            user_id=current_user.user_id,
            limit=limit,
            skip=skip
        )
        
        export_list = [
            {
                "export_id": exp.get("_id"),
                "job_id": exp.get("job_id"),
                "created_at": exp.get("created_at"),
                "name": exp.get("circuit_data", {}).get("metadata", {}).get("circuit_id"),
            }
            for exp in exports
        ]
        
        return {
            "status": "success",
            "exports": export_list,
            "total": len(export_list),
        }
    except Exception as e:
        logger.error(f"Error listing circuit exports: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list circuit exports")

