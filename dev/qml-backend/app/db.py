"""
MongoDB connection and database initialization.
Uses motor (async driver) for async operations.
"""
import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import ASCENDING, DESCENDING
from typing import Optional
from datetime import datetime

logger = logging.getLogger("qml_backend.db")

# Global database instance
_db: Optional[AsyncIOMotorDatabase] = None
_client: Optional[AsyncIOMotorClient] = None


async def connect_to_mongo(mongodb_uri: str, db_name: str) -> AsyncIOMotorDatabase:
    """
    Connect to MongoDB and initialize database.
    Creates indexes for optimal query performance.
    
    Args:
        mongodb_uri: MongoDB connection string
        db_name: Database name
        
    Returns:
        AsyncIOMotorDatabase instance
    """
    global _db, _client
    
    try:
        _client = AsyncIOMotorClient(mongodb_uri, serverSelectionTimeoutMS=5000)
        # Verify connection
        await _client.admin.command("ping")
        logger.info(f"Successfully connected to MongoDB at {mongodb_uri}")
        
        _db = _client[db_name]
        
        # Initialize collections and indexes
        await _init_collections(_db)
        logger.info(f"Database '{db_name}' initialized successfully")
        
        return _db
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        raise


async def close_mongo_connection():
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")


async def _init_collections(db: AsyncIOMotorDatabase) -> None:
    """
    Initialize collections and create indexes.
    
    Collections:
    - jobs: Training job records
    - datasets: Dataset metadata and preprocessing configs
    - training_results: Final training results and metrics
    - datasets_cache: Cached preprocessed datasets
    """
    
    # Jobs collection: ensure exists, clean legacy fields, create useful indexes
    if "jobs" not in await db.list_collection_names():
        await db.create_collection("jobs")
    jobs = db["jobs"]

    # Remove legacy or malformed documents that have job_id fields set to null
    # (we store job id as the document _id). This keeps a unique index from failing
    # if old documents used a separate 'job_id' field with null values.
    try:
        await jobs.delete_many({"job_id": None})
        await jobs.delete_many({"job_id": {"$exists": False}})
    except Exception:
        # best-effort cleanup; ignore errors here
        pass

    try:
        # Use indexes on status and created_at; do NOT create a unique index on
        # a separate 'job_id' field because job id is stored as the document _id.
        await jobs.create_index([("status", ASCENDING)])
        await jobs.create_index([("created_at", DESCENDING)])
    except Exception as e:
        logger.debug(f"Index creation for 'jobs' raised: {e}")
    logger.info("Initialized 'jobs' collection with indexes")
    
    # Datasets collection
    if "datasets" not in await db.list_collection_names():
        await db.create_collection("datasets")
    datasets = db["datasets"]
    try:
        # Index on metadata.filename (nested field) for fast lookups by filename
        await datasets.create_index([("metadata.filename", ASCENDING)], unique=True)
        await datasets.create_index([("created_at", DESCENDING)])
    except Exception as e:
        logger.debug(f"Index already exists for 'datasets': {e}")
    logger.info("Initialized 'datasets' collection with indexes")
    
    # Training results collection
    if "training_results" not in await db.list_collection_names():
        await db.create_collection("training_results")
    results = db["training_results"]
    try:
        # Results are keyed by _id == job_id; avoid creating a separate job_id index.
        # Create index on dataset_id for queries and created_at for sorting.
        await results.create_index([("dataset_id", ASCENDING)])
        await results.create_index([("created_at", DESCENDING)])
    except Exception as e:
        logger.debug(f"Index already exists for 'training_results': {e}")
    logger.info("Initialized 'training_results' collection with indexes")
    
    # Dataset cache collection
    if "datasets_cache" not in await db.list_collection_names():
        await db.create_collection("datasets_cache")
    cache = db["datasets_cache"]
    try:
        await cache.create_index([("dataset_hash", ASCENDING)], unique=True)
        # TTL index: auto-delete after 30 days (2592000 seconds)
        await cache.create_index([("created_at", ASCENDING)], expireAfterSeconds=2592000)
    except Exception as e:
        logger.debug(f"Index already exists for 'datasets_cache': {e}")
    logger.info("Initialized 'datasets_cache' collection with TTL index")


def get_database() -> AsyncIOMotorDatabase:
    """Get global database instance."""
    if _db is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo first.")
    return _db


def get_collection(collection_name: str) -> AsyncIOMotorCollection:
    """
    Get a specific collection from the database.
    
    Args:
        collection_name: Name of the collection
        
    Returns:
        AsyncIOMotorCollection instance
    """
    db = get_database()
    return db[collection_name]
