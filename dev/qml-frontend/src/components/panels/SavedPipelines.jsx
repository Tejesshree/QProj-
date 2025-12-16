import React, { useState, useEffect } from "react";
import "../../styles/savedPipelines.css";

export default function SavedPipelines({ token, onLoadPipeline, onBackClick }) {
  const [pipelines, setPipelines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedPipeline, setSelectedPipeline] = useState(null);

  useEffect(() => {
    if (token) {
      fetchPipelines();
    }
  }, [token]);

  async function fetchPipelines() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch("http://127.0.0.1:8000/api/pipelines", {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        throw new Error(`Failed to fetch pipelines: ${response.statusText}`);
      }

      const data = await response.json();
      setPipelines(data.pipelines || []);
    } catch (err) {
      console.error("Error fetching pipelines:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleLoadPipeline(pipelineId) {
    if (!onLoadPipeline || typeof onLoadPipeline !== 'function') {
      alert("Load function not available. Please refresh the page.");
      return;
    }

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/pipelines/${pipelineId}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`Failed to load pipeline: ${response.statusText}`);
      }

      const data = await response.json();
      const pipeline = data.pipeline;

      // Call the parent callback to load pipeline into canvas
      console.log('Passing pipeline.job_id to onLoadPipeline:', pipeline.job_id);
      onLoadPipeline({
        nodes: pipeline.nodes,
        edges: pipeline.edges,
        result: pipeline.result,
        job_id: pipeline.job_id,
        filename: pipeline.filename,
        pipelineId: pipeline.pipeline_id,
      });

      console.log("Pipeline loaded successfully:", pipeline.filename);
    } catch (err) {
      console.error("Error loading pipeline:", err);
      alert("Failed to load pipeline: " + err.message);
    }
  }

  async function handleDeletePipeline(pipelineId, e) {
    e.stopPropagation();
    
    if (!window.confirm("Are you sure you want to delete this pipeline?")) {
      return;
    }

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/pipelines/${pipelineId}`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`Failed to delete pipeline: ${response.statusText}`);
      }

      // Remove from list
      setPipelines((prev) => prev.filter((p) => p.pipeline_id !== pipelineId));
      if (selectedPipeline?.pipeline_id === pipelineId) {
        setSelectedPipeline(null);
      }
      console.log("Pipeline deleted successfully");
    } catch (err) {
      console.error("Error deleting pipeline:", err);
      alert("Failed to delete pipeline: " + err.message);
    }
  }

  if (loading) {
    return <div className="saved-pipelines-container"><p className="loading">Loading pipelines...</p></div>;
  }

  if (error) {
    return <div className="saved-pipelines-container"><p className="error">Error: {error}</p></div>;
  }

  if (pipelines.length === 0) {
    return (
      <div className="saved-pipelines-container">
        <p className="empty-state">No saved pipelines yet. Run a pipeline to save it!</p>
      </div>
    );
  }

  return (
    <div className="saved-pipelines-full">
      {/* Header */}
      <div className="saved-pipelines-header">
        <div className="pipelines-header-left">
          {onBackClick && (
            <button 
              onClick={onBackClick}
              className="btn-back-pipelines"
              title="Back to Profile"
            >
              ← Back
            </button>
          )}
          <h2>My Saved Pipelines</h2>
        </div>
        <button 
          onClick={fetchPipelines}
          className="btn-refresh-header"
          title="Refresh the list"
        >
          <svg className="refresh-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6M1 20v-6h6M3.51 9a9 9 0 0114.85-3.36M20.49 15a9 9 0 01-14.85 3.36"/>
          </svg>
          Refresh
        </button>
      </div>

      {/* Pipelines Grid */}
      <div className="pipelines-grid">
        {pipelines.map((pipeline) => {
          // Extract node configurations from nodes array
          const getNodeConfig = (nodes) => {
            const config = {};
            if (nodes && Array.isArray(nodes)) {
              nodes.forEach((node) => {
                if (node.data) {
                  if (node.data.featureMap) config.featureMap = node.data.featureMap;
                  if (node.data.entanglementType) config.entanglementType = node.data.entanglementType;
                  if (node.data.ansatzType) config.ansatzType = node.data.ansatzType;
                  if (node.data.optimizer) config.optimizer = node.data.optimizer;
                }
              });
            }
            return config;
          };

          const nodeConfig = getNodeConfig(pipeline.nodes);
          
          // Extract dataset name from payload
          let datasetName = 'Unknown';
          console.log("Pipeline payload:", pipeline.payload); // Debug log
          
          if (pipeline.payload && typeof pipeline.payload === 'object') {
            // Handle both direct payload and nested dataset objects
            const dataset = pipeline.payload.dataset || pipeline.payload;
            
            if (dataset) {
              // Try different sources of dataset name
              let rawName = 
                dataset.filename || 
                dataset.csv_path || 
                dataset.source ||
                'Unknown';
              
              // Extract just the filename if it's a full path
              if (rawName && rawName.includes('/')) {
                rawName = rawName.split('/').pop();
              }
              if (rawName && rawName.includes('\\')) {
                rawName = rawName.split('\\').pop();
              }
              
              // Format the dataset name nicely
              datasetName = rawName;
              
              // Capitalize built-in dataset names (xor, iris, unsw_v2)
              if (['xor', 'iris', 'unsw_v2'].includes(datasetName.toLowerCase())) {
                datasetName = datasetName.toUpperCase();
              }
            }
          }

          return (
            <div
              key={pipeline.pipeline_id}
              className={`pipeline-card ${selectedPipeline?.pipeline_id === pipeline.pipeline_id ? 'selected' : ''}`}
              onClick={() => setSelectedPipeline(pipeline)}
            >
              <div className="pipeline-card-header">
                <h3>{pipeline.filename}</h3>
                <button
                  onClick={(e) => handleDeletePipeline(pipeline.pipeline_id, e)}
                  className="btn-card-delete"
                  title="Delete this pipeline"
                >
                  ✕
                </button>
              </div>
              <div className="pipeline-card-body">
                <p className="pipeline-date">
                  {new Date(pipeline.created_at).toLocaleString()}
                </p>
                <p className="pipeline-id">ID: {pipeline.job_id ? `${pipeline.job_id.substring(0, 8)}...` : 'N/A'}</p>
                
                {/* Dataset Information - Only Display Dataset Name */}
                <div className="pipeline-info-section">
                  <p className="info-label">DATASET:</p>
                  <p className="info-value">{datasetName}</p>
                </div>
              </div>
              <button
                onClick={() => handleLoadPipeline(pipeline.pipeline_id)}
                className="btn-card-load"
              >
                Load Pipeline →
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
