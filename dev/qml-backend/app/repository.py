"""
MongoDB repository layer for data access.
Provides async CRUD operations for jobs, datasets, and results.
"""
import logging
import hashlib
from datetime import datetime
from pymongo import ReturnDocument
from typing import Optional, Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection

from app.mongo_models import (
    JobDocument, JobStatus, DatasetDocument, TrainingResultDocument,
    DatasetCacheDocument, PipelineDocument, DatasetMetadata, PreprocessingConfig
)

logger = logging.getLogger("qml_backend.repository")


class JobRepository:
    """Repository for job operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["jobs"]
    
    async def create_job(self, job_id: str, payload: Dict[str, Any], user_id: Optional[str] = None) -> JobDocument:
        """Create a new job document."""
        job_doc = JobDocument(
            job_id=job_id,
            user_id=user_id,
            status=JobStatus.QUEUED,
            payload=payload,
        )
        
        try:
                await self.collection.insert_one(job_doc.model_dump(by_alias=True))
                logger.info(f"Created job {job_id}")
        except Exception as e:
                # Check if it's a duplicate key error
                if "duplicate key" in str(e).lower():
                    logger.warning(f"Job {job_id} already exists, retrieving existing job")
                    existing = await self.get_job(job_id)
                    if existing:
                        return existing
                raise
        
        return job_doc
    
    async def get_job(self, job_id: str) -> Optional[JobDocument]:
        """Retrieve a job by ID."""
        doc = await self.collection.find_one({"_id": job_id})
        if doc:
            return JobDocument(**doc)
        return None
    
    async def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        **kwargs
    ) -> Optional[JobDocument]:
        """Update job status and optional fields (error, progress, etc)."""
        update_data = {"status": status.value}
        
        if status == JobStatus.RUNNING:
            update_data["started_at"] = datetime.utcnow()
        elif status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
            update_data["completed_at"] = datetime.utcnow()
        
        update_data.update(kwargs)
        
        result = await self.collection.find_one_and_update(
            {"_id": job_id},
            {"$set": update_data},
            return_document=ReturnDocument.AFTER
        )
        
        if result:
            logger.info(f"Updated job {job_id} status to {status.value}")
            return JobDocument(**result)
        return None
    
    async def update_job_progress(self, job_id: str, progress: int) -> bool:
        """Update job progress (0-100)."""
        progress = max(0, min(100, progress))  # Clamp to 0-100
        result = await self.collection.update_one(
            {"_id": job_id},
            {"$set": {"progress": progress}}
        )
        return result.modified_count > 0
    
    async def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        limit: int = 50,
        skip: int = 0
    ) -> List[JobDocument]:
        """List jobs with optional status filter."""
        query = {}
        if status:
            query["status"] = status.value
        
        cursor = self.collection.find(query).skip(skip).limit(limit).sort("created_at", -1)
        docs = await cursor.to_list(length=None)
        return [JobDocument(**doc) for doc in docs]
    
    async def count_completed_jobs(self, user_id: str) -> int:
        """Count completed jobs for a user."""
        count = await self.collection.count_documents({
            "user_id": user_id,
            "status": JobStatus.COMPLETED.value
        })
        return count
    
    async def delete_job(self, job_id: str) -> bool:
        """Delete a job document."""
        result = await self.collection.delete_one({"_id": job_id})
        return result.deleted_count > 0


class DatasetRepository:
    """Repository for dataset operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["datasets"]
    
    async def create_dataset(
        self,
        dataset_id: str,
        filename: str,
        filepath: str,
        metadata: Dict[str, Any],
        preprocessing: Dict[str, Any]
    ) -> DatasetDocument:
        """Create a new dataset document."""
        dataset_doc = DatasetDocument(
            dataset_id=dataset_id,
            metadata=DatasetMetadata(
                filename=filename,
                filepath=filepath,
                hash=_compute_hash(f"{filename}:{filepath}"),
                **metadata
            ),
            preprocessing=PreprocessingConfig(**preprocessing) if preprocessing else PreprocessingConfig()
        )
        
        await self.collection.insert_one(dataset_doc.model_dump(by_alias=True))
        logger.info(f"Created dataset {dataset_id}")
        return dataset_doc
    
    async def get_dataset(self, dataset_id: str) -> Optional[DatasetDocument]:
        """Retrieve a dataset by ID."""
        doc = await self.collection.find_one({"_id": dataset_id})
        if doc:
            return DatasetDocument(**doc)
        return None
    
    async def get_dataset_by_filename(self, filename: str) -> Optional[DatasetDocument]:
        """Retrieve a dataset by filename."""
        doc = await self.collection.find_one({"metadata.filename": filename})
        if doc:
            return DatasetDocument(**doc)
        return None
    
    async def list_datasets(self, limit: int = 50, skip: int = 0) -> List[DatasetDocument]:
        """List all datasets."""
        cursor = self.collection.find({}).skip(skip).limit(limit).sort("created_at", -1)
        docs = await cursor.to_list(length=None)
        return [DatasetDocument(**doc) for doc in docs]
    
    async def update_dataset(
        self,
        dataset_id: str,
        **kwargs
    ) -> Optional[DatasetDocument]:
        """Update dataset metadata."""
        update_data = {"updated_at": datetime.utcnow()}
        update_data.update(kwargs)
        
        result = await self.collection.find_one_and_update(
            {"_id": dataset_id},
            {"$set": update_data},
            return_document=ReturnDocument.AFTER
        )
        
        if result:
            return DatasetDocument(**result)
        return None
    
    async def delete_dataset(self, dataset_id: str) -> bool:
        """Delete a dataset document."""
        result = await self.collection.delete_one({"_id": dataset_id})
        return result.deleted_count > 0


class TrainingResultRepository:
    """Repository for training results."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["training_results"]
    
    async def save_result(
        self,
        job_id: str,
        dataset_id: str,
        result_data: Dict[str, Any]
    ) -> TrainingResultDocument:
        """Save training result."""
        result_doc = TrainingResultDocument(
            job_id=job_id,
            dataset_id=dataset_id,
            **result_data
        )
        
        await self.collection.insert_one(result_doc.model_dump(by_alias=True))
        logger.info(f"Saved training result for job {job_id}")
        return result_doc
    
    async def get_result(self, job_id: str) -> Optional[TrainingResultDocument]:
        """Retrieve a result by job ID."""
        doc = await self.collection.find_one({"_id": job_id})
        if doc:
            return TrainingResultDocument(**doc)
        return None
    
    async def list_results(
        self,
        dataset_id: Optional[str] = None,
        limit: int = 50,
        skip: int = 0
    ) -> List[TrainingResultDocument]:
        """List training results with optional dataset filter."""
        query = {}
        if dataset_id:
            query["dataset_id"] = dataset_id
        
        cursor = self.collection.find(query).skip(skip).limit(limit).sort("created_at", -1)
        docs = await cursor.to_list(length=None)
        return [TrainingResultDocument(**doc) for doc in docs]
    
    async def delete_result(self, job_id: str) -> bool:
        """Delete a result document."""
        result = await self.collection.delete_one({"_id": job_id})
        return result.deleted_count > 0
    
    async def update_circuit_data(
        self,
        job_id: str,
        circuit_json: str,
        circuit_metadata: Dict[str, Any]
    ) -> bool:
        """Update result document with circuit export data after training completes.
        
        Args:
            job_id: The training job ID
            circuit_json: Complete circuit as JSON string
            circuit_metadata: Reproducibility metadata dictionary
            
        Returns:
            True if update successful, False otherwise
        """
        result = await self.collection.update_one(
            {"_id": job_id},
            {"$set": {
                "circuit_json": circuit_json,
                "circuit_metadata": circuit_metadata,
                "updated_at": datetime.utcnow()
            }}
        )
        if result.modified_count > 0:
            logger.info(f"Updated circuit data for job {job_id}")
            return True
        return False


class DatasetCacheRepository:
    """Repository for cached preprocessed datasets."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["datasets_cache"]
    
    async def get_cached(self, dataset_hash: str) -> Optional[DatasetCacheDocument]:
        """Retrieve cached dataset by hash."""
        doc = await self.collection.find_one({"_id": dataset_hash})
        if doc:
            return DatasetCacheDocument(**doc)
        return None
    
    async def save_cache(
        self,
        dataset_hash: str,
        dataset_id: str,
        data: Dict[str, Any]
    ) -> DatasetCacheDocument:
        """Save preprocessed dataset to cache."""
        cache_doc = DatasetCacheDocument(
            dataset_hash=dataset_hash,
            dataset_id=dataset_id,
            **data
        )
        
        await self.collection.insert_one(cache_doc.model_dump(by_alias=True))
        logger.info(f"Cached dataset with hash {dataset_hash}")
        return cache_doc
    
    async def delete_cache(self, dataset_hash: str) -> bool:
        """Delete a cached dataset."""
        result = await self.collection.delete_one({"_id": dataset_hash})
        return result.deleted_count > 0


class PipelinesRepository:
    """Repository for saved user pipelines."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["pipelines"]
    
    async def save_pipeline(
        self,
        pipeline_id: str,
        user_id: str,
        filename: str,
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, Any]],
        job_id: Optional[str],
        payload: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None
    ) -> PipelineDocument:
        """Save a user pipeline snapshot."""
        pipeline_doc = PipelineDocument(
            pipeline_id=pipeline_id,
            user_id=user_id,
            filename=filename,
            nodes=nodes,
            edges=edges,
            job_id=job_id,
            payload=payload,
            result=result
        )
        
        await self.collection.insert_one(pipeline_doc.model_dump(by_alias=True))
        logger.info(f"Saved pipeline {pipeline_id} for user {user_id}")
        return pipeline_doc
    
    async def get_pipeline(self, pipeline_id: str) -> Optional[PipelineDocument]:
        """Retrieve a pipeline by ID."""
        doc = await self.collection.find_one({"_id": pipeline_id})
        if doc:
            return PipelineDocument(**doc)
        return None
    
    async def list_user_pipelines(
        self,
        user_id: str,
        limit: int = 50,
        skip: int = 0
    ) -> List[PipelineDocument]:
        """List all pipelines for a user."""
        cursor = self.collection.find({"user_id": user_id}).skip(skip).limit(limit).sort("created_at", -1)
        docs = await cursor.to_list(length=None)
        return [PipelineDocument(**doc) for doc in docs]
    
    async def count_user_pipelines(self, user_id: str) -> int:
        """Count total pipelines for a user."""
        count = await self.collection.count_documents({"user_id": user_id})
        return count
    
    async def delete_pipeline(self, pipeline_id: str) -> bool:
        """Delete a pipeline document."""
        result = await self.collection.delete_one({"_id": pipeline_id})
        return result.deleted_count > 0


class CircuitRepository:
    """Repository for circuit export/import operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection: AsyncIOMotorCollection = db["circuit_exports"]
    
    async def save_circuit_export(
        self,
        export_id: str,
        user_id: str,
        job_id: str,
        circuit_data: Dict[str, Any]
    ) -> bool:
        """Save a circuit export to the database."""
        try:
            export_doc = {
                "_id": export_id,
                "user_id": user_id,
                "job_id": job_id,
                "circuit_data": circuit_data,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
            await self.collection.insert_one(export_doc)
            logger.info(f"Saved circuit export {export_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to save circuit export: {str(e)}")
            raise
    
    async def get_circuit_export(self, export_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a circuit export by ID."""
        doc = await self.collection.find_one({"_id": export_id})
        return doc
    
    async def list_user_circuit_exports(
        self,
        user_id: str,
        limit: int = 50,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        """List circuit exports for a user."""
        cursor = self.collection.find({"user_id": user_id}).skip(skip).limit(limit).sort("created_at", -1)
        docs = await cursor.to_list(length=None)
        return docs
    
    async def delete_circuit_export(self, export_id: str) -> bool:
        """Delete a circuit export."""
        result = await self.collection.delete_one({"_id": export_id})
        return result.deleted_count > 0
    
    async def update_circuit_metadata(
        self,
        export_id: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """Update circuit metadata."""
        result = await self.collection.update_one(
            {"_id": export_id},
            {"$set": {
                "circuit_data.metadata": metadata,
                "updated_at": datetime.utcnow()
            }}
        )
        return result.modified_count > 0


class RepositoryFactory:
    """Factory for creating repository instances."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self._jobs_repo: Optional[JobRepository] = None
        self._datasets_repo: Optional[DatasetRepository] = None
        self._results_repo: Optional[TrainingResultRepository] = None
        self._cache_repo: Optional[DatasetCacheRepository] = None
        self._pipelines_repo: Optional[PipelinesRepository] = None
        self._circuits_repo: Optional[CircuitRepository] = None
    
    @property
    def jobs(self) -> JobRepository:
        if self._jobs_repo is None:
            self._jobs_repo = JobRepository(self.db)
        return self._jobs_repo
    
    @property
    def datasets(self) -> DatasetRepository:
        if self._datasets_repo is None:
            self._datasets_repo = DatasetRepository(self.db)
        return self._datasets_repo
    
    @property
    def results(self) -> TrainingResultRepository:
        if self._results_repo is None:
            self._results_repo = TrainingResultRepository(self.db)
        return self._results_repo
    
    @property
    def cache(self) -> DatasetCacheRepository:
        if self._cache_repo is None:
            self._cache_repo = DatasetCacheRepository(self.db)
        return self._cache_repo
    
    @property
    def pipelines(self) -> PipelinesRepository:
        if self._pipelines_repo is None:
            self._pipelines_repo = PipelinesRepository(self.db)
        return self._pipelines_repo
    
    @property
    def circuits(self) -> CircuitRepository:
        if self._circuits_repo is None:
            self._circuits_repo = CircuitRepository(self.db)
        return self._circuits_repo


def _compute_hash(value: str) -> str:
    """Compute SHA256 hash of a string."""
    return hashlib.sha256(value.encode()).hexdigest()

