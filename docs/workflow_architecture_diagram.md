

## System Architecture

![System Architecture](./QML_Workflow_System_Architecture.png)

## Overview

User designs a QML pipeline using the React-based visual builder.
Pipeline configuration is submitted to the FastAPI backend as JSON.
Backend authenticates the user and validates the pipeline structure.
Asynchronous job is created to execute the pipeline without UI blocking.
Pipeline definition is persisted for reuse and versioning.
QML core constructs the quantum circuit from pipeline components.
Circuit is transpiled into an intermediate representation.
Simulator performs state vector updates and quantum measurements.
Training metrics and outputs are generated after execution.
Job status and results are stored in the database.
Trained circuit exported for reproducibility and sharing.
Frontend polls job status and renders final results.

## 1. Frontend → Backend (FastAPI)

### Connection
Frontend (React + ReactFlow) → Backend (FastAPI)

### Why this connection exists
The frontend is responsible only for user interaction and configuration  
All execution, validation, and persistence are backend responsibilities  
FastAPI serves as the single HTTP entry point for the system  


Frontend → Backend (FastAPI) via HTTP (e.g., fetch('/api/run-pipeline') calls @app.post("/api/run-pipeline") in main.py).

### Endpoints:
Auth user  
Pipeline service  
Dataset service  
Job Manager  
Circuit service  

---

## 2. Backend (FastAPI) → User Repository

### Connection
Auth/User endpoints → UserRepository

### Why this connection exists
Authentication and authorization require direct access to user credentials  
User data is isolated from other domain entities for security  
Auth logic must remain centralized in the backend  

---

## 3. Backend → Pipeline Repository

### Connection
Pipeline endpoints → PipelineRepository

### Why this connection exists
Pipelines represent design-time artifacts  
They store:  
Nodes  
Edges  
Configuration metadata  
Pipelines must be saved and restored independently of execution  

---

## 4. Backend → Job Repository

### Connection
Job endpoints → JobRepository

### Why this connection exists
Jobs represent asynchronous execution instances  
They track:  
Status (QUEUED, RUNNING, COMPLETED, FAILED)  
Progress  
Ownership  
Jobs decouple long-running training from the UI  

### Why Job is required
Prevents UI blocking  
Enables polling and monitoring  
Allows concurrent training runs  

---

## 5. Backend → Training Results Repository

### Connection
Backend → TrainingResultsRepository

### Why this connection exists
Training results are execution artifacts  
They must be:  
Persisted after job completion  
Retrieved later for visualization  
Results should not be stored inside job or pipeline documents  

### Why results are written only by backend
Ensures consistency  
Prevents partial or corrupted writes  
Centralizes execution outcome handling  

---

## 6. Backend → Circuit Export Repository

### Connection
Circuit endpoints → CircuitRepository

### Why this connection exists
Circuit export is a post-training feature  
Exports enable:  
Reproducibility  
Sharing  
External validation  
Circuit exports are not pipelines and not jobs  

### Why CircuitRepository is separate
Different lifecycle from pipelines  
Different schema from training results  
Must support multiple formats (QASM, JSON)  

---

## 7. Backend → QML Core Simulator

### Connection
Backend → Quantum Simulation Core

### Why this connection exists
Backend orchestrates execution  
QML Core:  
Builds circuits  
Runs simulations  
Computes results  
QML Core must remain stateless and backend-agnostic  

### Why QML Core does not access repositories
Prevents mixing execution and persistence  
Allows future hardware backends  
Keeps simulator reusable and testable  

---

## 8. Job → Quantum Execution Flow

### Connection
Job → CircuitObject → Transpiler → IR → State Vector → Measurement

### Why this flow exists
Enforces that only jobs can trigger execution  
Prevents accidental or partial runs  
Maintains reproducibility and traceability  

---

Backend -> Frontend : HTTP Response , the JSON Payload  
Backend -> Auth UI : Return JWT token and user info  
Pipeline builder: confirms the jobs are completed enables polling fo results. Returns job_id  
Result -> display training result, return job status/results
