import React from "react";
import ReactFlow, { Background, Controls } from "reactflow";
import "reactflow/dist/style.css";
import { MdDownload, MdUpload, MdSave, MdBarChart, MdArrowBack, MdDelete } from "react-icons/md";

import DatasetNode from "../components/nodes/DatasetNode";
import FeatureMapNode from "../components/nodes/FeatureMapNode";
import AnsatzNode from "../components/nodes/AnsatzNode";
import OptimizerNode from "../components/nodes/OptimizerNode";
import MetricsNode from "../components/nodes/MetricsNode";

import NodeProperties from "../components/panels/NodeProperties";

import { runPipeline } from "../hooks/usePipelineAPI";   // backend API call

import ResultsPanel from "../components/panels/ResultsPanel";
import ExportCircuitModal from "../components/modals/ExportCircuitModal";
import ImportCircuitModal from "../components/modals/ImportCircuitModal";

import {
  applyNodeChanges,
  applyEdgeChanges
} from "reactflow";


/* Node types for canvas - will be memoized inside component to avoid ReactFlow warning */

export default function PipelineBuilder({ token, user, onLogout, onRegisterLoadPipeline, pipelineState, setPipelineState, onRestoreWorkingPipeline }) {
  // Use preserved state from App, with fallback to local state
  const [nodes, setNodes] = React.useState(pipelineState?.nodes || []);
  const [edges, setEdges] = React.useState(pipelineState?.edges || []);
  const [selectedNode, setSelectedNode] = React.useState(pipelineState?.selectedNode || null);
  const [loading, setLoading] = React.useState(false);
  const [pipelineResult, setPipelineResult] = React.useState(pipelineState?.pipelineResult || null);
  const [showProfileMenu, setShowProfileMenu] = React.useState(false);
  
  // Track loaded pipeline mode - initialize from pipelineState
  const [isViewMode, setIsViewMode] = React.useState(pipelineState?.isViewMode || false);
  const [loadedPipelineId, setLoadedPipelineId] = React.useState(pipelineState?.loadedPipelineId || null);
  const [loadedPipelineFilename, setLoadedPipelineFilename] = React.useState(pipelineState?.loadedPipelineFilename || null);
  const [originalNodes, setOriginalNodes] = React.useState([]);
  const [originalEdges, setOriginalEdges] = React.useState([]);
  const [originalResult, setOriginalResult] = React.useState(null);
  
  // Modal states for export/import
  const [showExportModal, setShowExportModal] = React.useState(false);
  const [showImportModal, setShowImportModal] = React.useState(false);
  // Dedicated state for export job id so export button can be enabled reliably
  const [exportJobId, setExportJobId] = React.useState(null);

  // Memoized nodeTypes for ReactFlow to avoid recreating the object on each render
  const nodeTypes = React.useMemo(() => ({
    datasetNode: DatasetNode,
    featureMapNode: FeatureMapNode,
    ansatzNode: AnsatzNode,
    optimizerNode: OptimizerNode,
    metricsNode: MetricsNode,
  }), []);

  // Update parent state whenever local state changes
  React.useEffect(() => {
    if (setPipelineState) {
      setPipelineState({
        nodes,
        edges,
        selectedNode,
        pipelineResult,
      });
    }
  }, [nodes, edges, selectedNode, pipelineResult, setPipelineState]);

  // -------------------------------------------------------------------
  // 🔥 LOAD SAVED PIPELINE
  // -------------------------------------------------------------------
  const loadSavedPipeline = React.useCallback((pipelineData) => {
    if (!pipelineData) return;
    
    const { nodes: savedNodes, edges: savedEdges, result, job_id, pipelineId, filename } = pipelineData;
    
    // Save current state before loading
    console.log("[Save] Saving current pipeline state:", { nodes, edges, pipelineResult });
    setOriginalNodes([...nodes]);
    setOriginalEdges([...edges]);
    setOriginalResult(pipelineResult);
    
    // Load nodes and edges into canvas
    console.log("Loading saved pipeline:", { savedNodes, savedEdges, pipelineId, job_id });
    setNodes(savedNodes || []);
    setEdges(savedEdges || []);
    
    // Set the result so it displays in the right panel
    // Include job_id in the result for export functionality
    if (result) {
      const resultWithJobId = {
        ...result,
        job_id: job_id
      };
      setPipelineResult(resultWithJobId);
      // Ensure export job id is set from the loaded pipeline
      if (job_id) setExportJobId(job_id);
    } else if (job_id) {
      // No full result saved, but the pipeline has an associated job_id.
      // Create a lightweight pipelineResult so the Export button can work
      const minimalResult = { job_id };
      setPipelineResult(minimalResult);
      setExportJobId(job_id);
      console.log('Loaded pipeline has job_id but no result payload. Setting minimal pipelineResult for export.', job_id);
    }
    
    // Enter view mode and track which pipeline is loaded
    setIsViewMode(true);
    setLoadedPipelineId(pipelineId);
    // Remember the original filename so "Save as New Version" can reuse it
    if (filename) setLoadedPipelineFilename(filename);
    
    // Deselect any node
    setSelectedNode(null);
    
    console.log("✅ View mode activated for pipeline:", pipelineId);
  }, [nodes, edges, pipelineResult]);

  // Register loadSavedPipeline function with parent so ProfilePage can call it
  React.useEffect(() => {
    if (onRegisterLoadPipeline && typeof onRegisterLoadPipeline === 'function') {
      onRegisterLoadPipeline(loadSavedPipeline);
    }
  }, [onRegisterLoadPipeline, loadSavedPipeline]);

  /* Add node */
  function addNode(type) {
    const id = `${type}_${crypto.randomUUID().slice(0, 4)}`;

    setNodes((nds) => [
      ...nds,
      {
        id,
        type,
        position: { x: 200 + nds.length * 150, y: 200 },
        data: {
          node_id: id,
          node_type: type,
          config: {},
        },
      },
    ]);
  }

  /* Update right-panel config */
  function updateNode(nodeId, newConfig) {
    setNodes((nodes) =>
      nodes.map((node) =>
        node.id === nodeId
          ? {
              ...node,
              data: {
                ...node.data,
                config: { ...node.data.config, ...newConfig },
              },
            }
          : node
      )
    );
  
    // Update selected node too so right panel re-renders
    if (selectedNode?.id === nodeId) {
      setSelectedNode((prev) => ({
        ...prev,
        data: {
          ...prev.data,
          config: { ...prev.data.config, ...newConfig },
        },
      }));
    }
  }
  

  /* Delete selected node and connected edges */
  function deleteSelectedNode() {
    if (!selectedNode) {
      return; // No node selected
    }

    if (isViewMode) {
      alert("❌ Cannot delete nodes in view mode. Switch to edit mode first.");
      return;
    }

    const nodeIdToDelete = selectedNode.id;

    // Remove the node
    setNodes((nds) => nds.filter((n) => n.id !== nodeIdToDelete));

    // Remove all edges connected to this node
    setEdges((eds) =>
      eds.filter(
        (edge) =>
          edge.source !== nodeIdToDelete && edge.target !== nodeIdToDelete
      )
    );

    // Deselect the node
    setSelectedNode(null);

    console.log(`🗑️ Node deleted: ${nodeIdToDelete}`);
  }

  /* Keyboard handler for Delete key */
  React.useEffect(() => {
    function handleKeyDown(e) {
      // Only handle Delete key
      if (e.key === "Delete") {
        e.preventDefault();
        deleteSelectedNode();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [selectedNode, isViewMode]);

  /* Edge connect */
  function onConnect(params) {
    setEdges((eds) => [...eds, params]);
  }

  function onNodesChange(changes) {
    setNodes((nds) => applyNodeChanges(changes, nds));
  }
  
  function onEdgesChange(changes) {
    setEdges((eds) => applyEdgeChanges(changes, eds));
  }

  // Go back from view mode
  const handleBackFromViewMode = React.useCallback(() => {
    console.log("🔙 Going back to ProfilePage. Restoring original working pipeline");
    
    // Call parent function to restore the working pipeline
    if (onRestoreWorkingPipeline) {
      onRestoreWorkingPipeline();
    }
    
    // Exit view mode
    setIsViewMode(false);
    setLoadedPipelineId(null);
    
    // Navigate back to profile page
    console.log("✅ Restored working pipeline and navigating back to profile");
    setTimeout(() => {
      window.location.hash = "#/profile";
    }, 100);
  }, [onRestoreWorkingPipeline]);
  

  // -------------------------------------------------------------------
  // 🔥 VALIDATE WORKFLOW ORDER: Dataset → FM → Ansatz → Optimizer
  // -------------------------------------------------------------------
  function validateWorkflowOrder(nodes, edges) {
    // Define required node types in correct order
    const requiredNodeTypes = ["datasetNode", "featureMapNode", "ansatzNode", "optimizerNode"];
    const nodeTypeLabels = {
      datasetNode: "Dataset",
      featureMapNode: "Feature Map",
      ansatzNode: "Ansatz",
      optimizerNode: "Optimizer"
    };

    // Check if all required nodes exist
    for (const nodeType of requiredNodeTypes) {
      const node = nodes.find((n) => n.type === nodeType);
      if (!node) {
        return {
          valid: false,
          error: `❌ Missing ${nodeTypeLabels[nodeType]} node. Required workflow: Dataset → FM → Ansatz → Optimizer`
        };
      }
    }

    // Find positions of each node for order validation
    const nodePositions = {};
    requiredNodeTypes.forEach((nodeType) => {
      const node = nodes.find((n) => n.type === nodeType);
      if (node) {
        nodePositions[nodeType] = { id: node.id, x: node.position.x };
      }
    });

    // Check if nodes are connected in the correct order
    const expectedSequence = ["datasetNode", "featureMapNode", "ansatzNode", "optimizerNode"];
    
    for (let i = 0; i < expectedSequence.length - 1; i++) {
      const currentType = expectedSequence[i];
      const nextType = expectedSequence[i + 1];
      
      const currentNode = nodes.find((n) => n.type === currentType);
      const nextNode = nodes.find((n) => n.type === nextType);
      
      // Check if edge exists from current to next
      const edgeExists = edges.some(
        (edge) => edge.source === currentNode.id && edge.target === nextNode.id
      );
      
      if (!edgeExists) {
        return {
          valid: false,
          error: `❌ Missing connection: ${nodeTypeLabels[currentType]} → ${nodeTypeLabels[nextType]}. Required workflow: Dataset → FM → Ansatz → Optimizer`
        };
      }
    }

    // Verify no invalid edges exist (e.g., backward edges or skipped nodes)
    for (const edge of edges) {
      const sourceNode = nodes.find((n) => n.id === edge.source);
      const targetNode = nodes.find((n) => n.id === edge.target);
      
      if (sourceNode && targetNode) {
        const sourceIndex = expectedSequence.indexOf(sourceNode.type);
        const targetIndex = expectedSequence.indexOf(targetNode.type);
        
        // Only allow edges between consecutive nodes or from non-workflow nodes
        if (sourceIndex >= 0 && targetIndex >= 0 && targetIndex !== sourceIndex + 1) {
          return {
            valid: false,
            error: `❌ Invalid workflow order: ${nodeTypeLabels[sourceNode.type]} should not connect to ${nodeTypeLabels[targetNode.type]}. Required sequence: Dataset → FM → Ansatz → Optimizer`
          };
        }
      }
    }

    return { valid: true, error: null };
  }

  // -------------------------------------------------------------------
  // 🔥 BUILD PAYLOAD FOR BACKEND
  // -------------------------------------------------------------------
  function buildPayload(nodes, edges) {
    const datasetNode = nodes.find((n) => n.type === "datasetNode");
    const featureMapNode = nodes.find((n) => n.type === "featureMapNode");
    const ansatzNode = nodes.find((n) => n.type === "ansatzNode");
    const optimizerNode = nodes.find((n) => n.type === "optimizerNode");

    // Dataset
    const datasetConfig = {
      source: datasetNode?.data.config.dataset || "xor",
    };

    // Add CSV-specific fields if source is CSV
    if (datasetConfig.source === "csv") {
      datasetConfig.csv_path = datasetNode?.data.config.csv_path;
      // Use 'filename' for consistency with backend expectations
      datasetConfig.filename = datasetNode?.data.config.csv_filename || datasetNode?.data.config.filename;
      datasetConfig.feature_columns = datasetNode?.data.config.feature_columns || [];
      datasetConfig.label_column = datasetNode?.data.config.label_column;
      datasetConfig.preprocessing = datasetNode?.data.config.preprocessing;
    }

    // Model: feature maps
    const fmMap = {
      ZZ: "zz_feature_map",
      RY: "ry_feature_map",
      Angle: "angle_feature_map",
      Z: "z_feature_map",
      Pauli: "pauli_feature_map",
    };

    const ansatzMap = {
      real_amplitude: "real_amp_ansatz",
      hardware_efficient: "hea_ansatz",
      twolocal: "twolocal_ansatz",
    };

    const modelConfig = {
      fm_type:
        fmMap[featureMapNode?.data.config.fm_type] || "zz_feature_map",
      ansatz_type:
        ansatzMap[ansatzNode?.data.config.ansatz_type] ||
        "real_amp_ansatz",
      layers: ansatzNode?.data.config.layers || 2,
      // Pass entanglement selection from feature map node (default to 'linear')
      entanglement: featureMapNode?.data.config.entanglement || "linear",
      // Angle-specific options
      rotation: featureMapNode?.data.config.rotation,
      n_qubits: featureMapNode?.data.config.n_qubits,
      // TwoLocal-specific options
      rotation_gates: ansatzNode?.data.config.rotation_gates,
      entanglement_gate: ansatzNode?.data.config.entanglement_gate,
      entanglement_pattern: ansatzNode?.data.config.entanglement_pattern,
    };

    // Training config
    const trainingConfig = {
      optimizer: optimizerNode?.data.config.optimizer || "spsa",
      epochs: optimizerNode?.data.config.max_iters || 20,
      lr: optimizerNode?.data.config.lr || 0.1,
      epsilon: optimizerNode?.data.config.epsilon || 0.05,
    };

    return {
      dataset: datasetConfig,
      model: modelConfig,
      training: trainingConfig,
      nodes: nodes,  // Include nodes for pipeline persistence
      edges: edges,  // Include edges for pipeline persistence
    };
  }

  // Extract high-level pipeline details for display
  function getPipelineDetails() {
    const datasetNode = nodes.find((n) => n.type === "datasetNode");
    const featureMapNode = nodes.find((n) => n.type === "featureMapNode");
    const ansatzNode = nodes.find((n) => n.type === "ansatzNode");
    const optimizerNode = nodes.find((n) => n.type === "optimizerNode");

    const dataset = datasetNode?.data?.config?.dataset || datasetNode?.data?.config?.filename || "Unknown";
    const featureMap = featureMapNode?.data?.config?.fm_type || featureMapNode?.data?.config?.type || "Default";
    const entanglement = featureMapNode?.data?.config?.entanglement || featureMapNode?.data?.config?.ent || "linear";
    const ansatz = ansatzNode?.data?.config?.ansatz_type || ansatzNode?.data?.config?.type || "real_amplitude";
    const optimizer = optimizerNode?.data?.config?.optimizer || optimizerNode?.data?.config?.type || "spsa";

    return { dataset, featureMap, entanglement, ansatz, optimizer };
  }
  // -------------------------------------------------------------------
  // 🔥 RUN PIPELINE BUTTON
  // -------------------------------------------------------------------
  async function handleRunPipeline() {
    try {
      // ✅ VALIDATE WORKFLOW ORDER FIRST
      const validation = validateWorkflowOrder(nodes, edges);
      if (!validation.valid) {
        alert(validation.error);
        return;
      }

      const payload = buildPayload(nodes, edges);
      
      // Validation: Check if dataset is CSV and all required fields are set
      if (payload.dataset.source === "csv") {
        if (!payload.dataset.filename && !payload.dataset.csv_path) {
          alert("❌ Error: Please select a CSV file from the dropdown");
          return;
        }
        if (!payload.dataset.feature_columns || payload.dataset.feature_columns.length === 0) {
          alert("❌ Error: Please select at least one feature column");
          return;
        }
        if (!payload.dataset.label_column) {
          alert("❌ Error: Please select a label column");
          return;
        }
      }
  
      console.log("➡ Sending payload:", payload);


      setLoading(true);
      const backendResponse = await runPipeline(payload, token);

      console.log("⬅ Backend Response:", backendResponse);

      // backendResponse contains { status: 'accepted', job_id, status_url }
      // show results panel immediately by deselecting any node
      setSelectedNode(null);

      // Store initial backend response (contains job_id)
      setPipelineResult(backendResponse);

      // 🔥 Poll backend for job completion and replace pipelineResult with the job response
      (async () => {
        const jobId = backendResponse.job_id;
        if (!jobId) {
          setLoading(false);
          return;
        }
        // set export job id immediately so export button is enabled
        setExportJobId(jobId);
        let attempts = 0;
        let jobCompleted = false;
        while (attempts < 60) { // max ~60s
          try {
            const r = await fetch(`http://127.0.0.1:8000/api/job/${jobId}`, {
              headers: {
                "Authorization": `Bearer ${token}`
              }
            });
            if (!r.ok) {
              console.warn('Failed to fetch job status', r.status);
            } else {
              const jobResp = await r.json();
              // jobResp shape: { status: 'success', job: {...}, result: {...}|null }
              // Update pipelineResult so ResultsPanel can render when available
              setPipelineResult(jobResp);
              // If backend returns job id in jobResp, ensure exportJobId is kept in sync
              const foundJobId = jobResp.job?.job_id || jobResp.job_id;
              if (foundJobId) setExportJobId(foundJobId);

              const jobStatus = jobResp.job?.status;
              if ((jobStatus === 'completed' || jobStatus === 'failed') && !jobCompleted) {
                jobCompleted = true;
                setLoading(false);
                // Only show alert after job is actually completed and result is available
                alert("Pipeline executed successfully!");
                break;
              }
            }
          } catch (err) {
            console.error('Error polling job status', err);
          }

          attempts += 1;
          await new Promise((res) => setTimeout(res, 1000));
        }
        // If polling loop ends without completion, reset loading
        if (!jobCompleted) setLoading(false);
      })();
  
    } catch (err) {
      setLoading(false);
      console.error("PIPELINE ERROR:", err);
      alert("Pipeline Error: " + err.message);
    }
  }

  // Handle saving edited pipeline as new version
  async function handleSaveAsNewVersion() {
    try {
      // Get the original pipeline name (without version suffix)
      // Prefer the stored loaded filename, fallback to a sensible default
      let originalName = 'pipeline';
      if (loadedPipelineFilename) {
        originalName = loadedPipelineFilename;
      } else if (loadedPipelineId) {
        originalName = document.querySelector('.right-panel h3')?.textContent || 'pipeline';
      }
      // Strip any existing _vN suffix to create a clean base name
      originalName = originalName.replace(/_v\d+$/i, '');
      
      const payload = buildPayload(nodes, edges);
      
      // Safely serialize nodes and edges - extract only needed properties
      const serializedNodes = nodes.map(node => ({
        id: node.id,
        type: node.type,
        position: node.position,
        data: node.data,
      }));

      const serializedEdges = edges.map(edge => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        animated: edge.animated,
      }));
      
      console.log("💾 Saving as new version with payload:", payload);
      console.log("📊 Serialized nodes:", serializedNodes);
      console.log("🔗 Serialized edges:", serializedEdges);
      
      const response = await fetch("http://127.0.0.1:8000/api/pipelines/save-version", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          pipeline_name: originalName,
          nodes: serializedNodes,
          edges: serializedEdges,
          payload: payload
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Failed to save pipeline version");
      }

      const data = await response.json();
      console.log("✅ Pipeline saved as new version:", data);
      
      alert(`✅ Pipeline saved as new version: ${data.filename}`);
      
      // Exit view mode
      setIsViewMode(false);
      setLoadedPipelineId(null);
      setOriginalNodes([]);
      setOriginalEdges([]);
      setOriginalResult(null);
      
      if (setPipelineState) {
        setPipelineState({
          nodes: serializedNodes,
          edges: serializedEdges,
          selectedNode: null,
          pipelineResult: null,
          isViewMode: false,
          loadedPipelineId: null,
        });
      }
      
      // Navigate to profile to see the new version
      setTimeout(() => {
        window.location.hash = "#/profile";
      }, 500);
      
    } catch (err) {
      console.error("Error saving pipeline version:", err);
      alert("Error: " + err.message);
    }
  }

  // -------------------------------------------------------------------
  // 🔥 EXPORT CIRCUIT
  // -------------------------------------------------------------------
  function handleExportCircuit() {
    const jobId = exportJobId || pipelineResult?.job?.job_id || pipelineResult?.job_id;
    if (!jobId) {
      alert("No job result to export. Please run the pipeline first or load a saved pipeline with results.");
      return;
    }
    // ensure modal receives the same job id we derived
    setExportJobId(jobId);
    setShowExportModal(true);
  }

  // -------------------------------------------------------------------
  // 🔥 IMPORT CIRCUIT
  // -------------------------------------------------------------------
  function handleImportCircuit() {
    setShowImportModal(true);
  }

  const handleImportSuccess = (importData, loadIntoBuilder = false) => {
    if (loadIntoBuilder && importData) {
      try {
        // Extract configs from imported data
        const modelConfig = importData.model_config || {};
        const trainingConfig = importData.training_config || {};
        const datasetConfig = importData.dataset_config || {};

        // Reverse mapping: backend fm_type -> frontend UI value
        const fmTypeMap = {
          "zz_feature_map": "ZZ",
          "ry_feature_map": "RY",
          "z_feature_map": "Z",
          "pauli_feature_map": "Pauli",
          "angle_feature_map": "Angle",
        };

        // Reverse mapping: backend ansatz_type -> frontend UI value
        const ansatzTypeMap = {
          "real_amp_ansatz": "real_amplitude",
          "hea_ansatz": "hardware_efficient",
          "twolocal_ansatz": "twolocal",
        };

        // Create unique node IDs
        const datasetId = `datasetNode_${crypto.randomUUID().slice(0, 4)}`;
        const featureMapId = `featureMapNode_${crypto.randomUUID().slice(0, 4)}`;
        const ansatzId = `ansatzNode_${crypto.randomUUID().slice(0, 4)}`;
        const optimizerId = `optimizerNode_${crypto.randomUUID().slice(0, 4)}`;
        const metricsId = `metricsNode_${crypto.randomUUID().slice(0, 4)}`;

        // Convert backend fm_type to frontend UI value
        const fmUIValue = fmTypeMap[modelConfig.fm_type] || "ZZ";
        
        // Convert backend ansatz_type to frontend UI value
        const ansatzUIValue = ansatzTypeMap[modelConfig.ansatz_type] || "real_amplitude";

        // Build nodes array with imported configurations
        const importedNodes = [
          {
            id: datasetId,
            type: "datasetNode",
            position: { x: 50, y: 150 },
            data: {
              node_id: datasetId,
              node_type: "datasetNode",
              config: {
                dataset: datasetConfig.source || "xor",
                csv_path: datasetConfig.csv_path,
                csv_filename: datasetConfig.filename,
                feature_columns: datasetConfig.feature_columns || [],
                label_column: datasetConfig.label_column,
                preprocessing: datasetConfig.preprocessing,
              },
            },
          },
          {
            id: featureMapId,
            type: "featureMapNode",
            position: { x: 300, y: 150 },
            data: {
              node_id: featureMapId,
              node_type: "featureMapNode",
              config: {
                fm_type: fmUIValue,
                entanglement: modelConfig.entanglement || "linear",
                scale: modelConfig.scale,
                // Angle Encoding fields
                rotation: modelConfig.rotation,
                n_qubits: modelConfig.n_qubits,
              },
            },
          },
          {
            id: ansatzId,
            type: "ansatzNode",
            position: { x: 550, y: 150 },
            data: {
              node_id: ansatzId,
              node_type: "ansatzNode",
              config: {
                ansatz_type: ansatzUIValue,
                layers: modelConfig.layers || 2,
                // TwoLocal fields
                rotation_gates: modelConfig.rotation_gates,
                entanglement_gate: modelConfig.entanglement_gate,
                entanglement_pattern: modelConfig.entanglement_pattern,
              },
            },
          },
          {
            id: optimizerId,
            type: "optimizerNode",
            position: { x: 800, y: 150 },
            data: {
              node_id: optimizerId,
              node_type: "optimizerNode",
              config: {
                optimizer: trainingConfig.optimizer || "spsa",
                max_iters: trainingConfig.epochs || 20,
                lr: trainingConfig.lr || 0.1,
                epsilon: trainingConfig.epsilon || 0.05,
              },
            },
          },
          {
            id: metricsId,
            type: "metricsNode",
            position: { x: 1050, y: 150 },
            data: {
              node_id: metricsId,
              node_type: "metricsNode",
              config: {},
            },
          },
        ];

        // Build edges to connect nodes in sequence
        const importedEdges = [
          { id: `e${datasetId}-${featureMapId}`, source: datasetId, target: featureMapId },
          { id: `e${featureMapId}-${ansatzId}`, source: featureMapId, target: ansatzId },
          { id: `e${ansatzId}-${optimizerId}`, source: ansatzId, target: optimizerId },
          { id: `e${optimizerId}-${metricsId}`, source: optimizerId, target: metricsId },
        ];

        // Clear current canvas and populate with imported nodes/edges
        setNodes(importedNodes);
        setEdges(importedEdges);
        setSelectedNode(null);
        setPipelineResult(null);

        // Close import modal
        setShowImportModal(false);

        alert("Circuit imported! Configuration loaded on canvas. You can now modify and run it.");
      } catch (err) {
        console.error("Error loading imported circuit into builder:", err);
        alert("Error loading circuit: " + err.message);
      }
    }
  };

  const handleExportSuccess = (exportData) => {
    console.log("Circuit exported successfully:", exportData);
  };

  // -------------------------------------------------------------------

  return (
    <div className="app-container">
      
      {/* Profile will appear at the right side of the header (same line) */}

      {/* BEAUTIFUL HEADER - SPANS FULL WIDTH */}
      <div className="quantora-header">
        <div style={{ width: 220, display: "flex", alignItems: "center", gap: 12 }}>
          {isViewMode && (
            <button
              onClick={handleBackFromViewMode}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "6px",
                background: "rgba(255, 255, 255, 0.2)",
                color: "white",
                border: "none",
                padding: "8px 16px",
                borderRadius: "6px",
                cursor: "pointer",
                fontWeight: "600",
                fontSize: "14px",
                transition: "background 0.3s",
                marginRight: "12px",
                marginLeft: "10px",
              }}
              onMouseEnter={(e) => {
                e.target.style.background = "rgba(255, 255, 255, 0.3)";
              }}
              onMouseLeave={(e) => {
                e.target.style.background = "rgba(255, 255, 255, 0.2)";
              }}
            >
              <span>← Back</span>
            </button>
          )}
        </div>
        <div style={{ flex: 1, textAlign: "center" }}>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            {isViewMode ? (
              <>
                <MdBarChart size={18} style={{ verticalAlign: 'middle' }} />
                <span>View Saved Pipeline</span>
              </>
            ) : (
              "Quantora: A Quantum-Aware Machine Learning Simulator"
            )}
          </span>
        </div>
        <div style={{ width: 375, display: "flex", justifyContent: "flex-end", alignItems: "center", paddingRight: 12, gap: 12 }}>
          <span style={{ color: "white", fontSize: "13px", fontWeight: "600" }}>{user?.username}</span>
          <div style={{ position: "relative", display: "inline-block" }}>
            <button
              onClick={() => setShowProfileMenu(!showProfileMenu)}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "6px",
                background: "rgba(255,255,255,0.08)",
                border: "1px solid rgba(255,255,255,0.12)",
                color: "white",
                padding: "6px 10px",
                borderRadius: "50px",
                cursor: "pointer",
                fontSize: "12px",
                fontWeight: "600",
                transition: "background 0.2s",
              }}
              onMouseEnter={(e) => {
                e.target.style.background = "rgba(255,255,255,0.16)";
              }}
              onMouseLeave={(e) => {
                e.target.style.background = "rgba(255,255,255,0.08)";
              }}
            >
              <div style={{
                width: "28px",
                height: "28px",
                borderRadius: "50%",
                background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: "12px",
                fontWeight: "700",
                color: "white",
              }}>{user?.username?.charAt(0).toUpperCase()}</div>
            </button>

            {showProfileMenu && (
              <div style={{
                position: "absolute",
                top: "44px",
                right: 0,
                background: "white",
                color: "#333",
                borderRadius: "10px",
                boxShadow: "0 10px 30px rgba(0,0,0,0.2)",
                zIndex: 1200,
                minWidth: "200px",
                overflow: "hidden",
              }}>
                <button
                  onClick={() => {
                    window.location.hash = "#/profile";
                    setShowProfileMenu(false);
                  }}
                  style={{
                    width: "100%",
                    padding: "12px 16px",
                    border: "none",
                    background: "none",
                    textAlign: "left",
                    cursor: "pointer",
                    fontSize: "14px",
                    color: "#667eea",
                    fontWeight: "600",
                  }}
                >
                   View Profile
                </button>
                <div style={{ borderTop: "1px solid #eee" }} />
                <button
                  onClick={() => { onLogout(); setShowProfileMenu(false); }}
                  style={{
                    width: "100%",
                    padding: "12px 16px",
                    border: "none",
                    background: "none",
                    textAlign: "left",
                    cursor: "pointer",
                    fontSize: "14px",
                    color: "#ff6b6b",
                    fontWeight: "600",
                  }}
                >
                   Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* CONTENT AREA: LEFT + CENTER + RIGHT */}
      <div className="content-wrapper">
        {/* LEFT PALETTE */}
        <div className="left-panel">
          <h3>Node Palette</h3>
          <div className="palette-item" onClick={() => addNode("datasetNode")}>
            Dataset
          </div>
          <div className="palette-item" onClick={() => addNode("featureMapNode")}>
            Feature Map
          </div>
          <div className="palette-item" onClick={() => addNode("ansatzNode")}>
            Ansatz
          </div>
          <div className="palette-item" onClick={() => addNode("optimizerNode")}>
            Optimizer
          </div>
          <div className="palette-item" onClick={() => addNode("metricsNode")}>
            Metrics
          </div>
        </div>

        {/* CENTER WRAPPER → contains canvas only */}
        <div className="center-wrapper">

      {/* CANVAS */}
      <div className="canvas-area">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={(e, node) => {
            // Toggle selection: if clicking same node, deselect; else select
            setSelectedNode(selectedNode?.id === node.id ? null : node);
          }}
          onPaneClick={() => setSelectedNode(null)}
          fitView
        >
          <Background />
          <Controls />
        </ReactFlow>
      </div>
      </div>

      {/* RIGHT PANEL */}
      <div className="right-panel">

        {/* Run button inside panel */}
        <button
          onClick={handleRunPipeline}
          disabled={loading}
          style={{
            padding: "10px 14px",
            background: "#3ccfff",
            color: "black",
            borderRadius: "6px",
            fontWeight: "bold",
            cursor: "pointer",
            border: "none",
            marginBottom: "10px",
            width: "100%",
          }}
        >
          {loading ? "Running…" : "Run Pipeline"}
        </button>

        {isViewMode && (
          <button
            onClick={handleSaveAsNewVersion}
            style={{
              padding: "10px 14px",
              background: "#51cf66",
              color: "black",
              borderRadius: "6px",
              fontWeight: "bold",
              cursor: "pointer",
              border: "none",
              marginBottom: "10px",
              width: "100%",
            }}
          >
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <MdSave size={16} />
              <span>Save as New Version</span>
            </span>
          </button>
        )}

        {/* Export/Import buttons */}
        <div style={{ display: "flex", gap: "8px", marginBottom: "10px" }}>
          {/* Export button - Always shown, enabled when there's a result */}
          <button
            onClick={handleExportCircuit}
            disabled={!exportJobId}
            title={exportJobId ? "Export circuit with metadata" : "Run pipeline first to export"}
            style={{
              flex: 1,
              padding: "10px 12px",
              background: "#854dffff",
              color: "white",
              borderRadius: "6px",
              fontWeight: "bold",
              cursor: exportJobId ? "pointer" : "not-allowed",
              border: "none",
              fontSize: "12px",
              opacity: exportJobId ? 1 : 0.5,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: "6px",
            }}
          >
            <MdDownload size={16} />
            Export
          </button>
          
          {/* Import button - Only shown in edit mode (not in view mode) */}
          {!isViewMode && (
            <button
              onClick={handleImportCircuit}
              title="Import circuit from JSON"
              style={{
                flex: 1,
                padding: "10px 12px",
                background: "#748ffc",
                color: "white",
                borderRadius: "6px",
                fontWeight: "bold",
                cursor: "pointer",
                border: "none",
                fontSize: "12px",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: "6px",
              }}
            >
              <MdUpload size={16} />
              Import
            </button>
          )}
        </div>

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
          <h3 style={{ margin: 0 }}>{selectedNode ? "Properties" : "Results"}</h3>
          
          {/* Delete icon button (top-right) */}
          {selectedNode && (
            <button
              onClick={deleteSelectedNode}
              disabled={isViewMode}
              style={{
                background: "none",
                border: "none",
                cursor: isViewMode ? "not-allowed" : "pointer",
                fontSize: "20px",
                padding: "4px 8px",
                opacity: isViewMode ? 0.4 : 1,
                transition: "opacity 0.2s",
              }}
              title={isViewMode ? "Cannot delete in view mode" : "Delete node (or press Delete key)"}
            >
              <MdDelete size={18} />
            </button>
          )}
        </div>

        {/* 🔥 PRIORITY ORDER:
            1. If user clicked node → show node properties
            2. Else if results exist → show Results Dashboard
            3. Else → show empty text
        */}
        {selectedNode ? (
          <>
            <NodeProperties node={selectedNode} updateNode={updateNode} />
            
            {/* If results exist, show them below the node properties so user sees both */}
            {pipelineResult && (
              <div style={{ marginTop: "12px" }}>
                <h4 style={{ margin: "8px 0" }}>Latest Results</h4>
                <ResultsPanel result={pipelineResult} />
              </div>
            )}
          </>
        ) : pipelineResult ? (
          <>
            {/* Pipeline details summary shown at the start of Results */}
            {(() => {
              const { dataset, featureMap, entanglement, ansatz, optimizer } = getPipelineDetails();
              return (
                <div style={{
                  background: '#111',
                  border: '1px solid rgba(255,255,255,0.04)',
                  padding: '12px',
                  borderRadius: '8px',
                  marginBottom: '12px'
                }}>
                  <h4 style={{ margin: '0 0 8px 0' }}>Pipeline Details</h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    <div><strong>Dataset:</strong> <span style={{ color: '#67e8f9' }}>{dataset}</span></div>
                    <div><strong>Feature Map:</strong> <span style={{ color: '#67e8f9' }}>{featureMap}</span></div>
                    <div><strong>Entanglement:</strong> <span style={{ color: '#67e8f9' }}>{entanglement}</span></div>
                    <div><strong>Ansatz:</strong> <span style={{ color: '#67e8f9' }}>{ansatz}</span></div>
                    <div><strong>Optimizer:</strong> <span style={{ color: '#67e8f9' }}>{optimizer}</span></div>
                  </div>
                </div>
              );
            })()}

            <ResultsPanel result={pipelineResult} />
          </>
        ) : (
          <p>Select a node or run pipeline…</p>
        )}

      </div>
      </div>

      {/* Export Circuit Modal */}
      <ExportCircuitModal 
        isOpen={showExportModal}
        onClose={() => setShowExportModal(false)}
        jobId={exportJobId || pipelineResult?.job?.job_id || pipelineResult?.job_id}
        token={token}
        onExportSuccess={handleExportSuccess}
      />

      {/* Import Circuit Modal */}
      <ImportCircuitModal 
        isOpen={showImportModal}
        onClose={() => setShowImportModal(false)}
        token={token}
        onImportSuccess={handleImportSuccess}
      />
    </div>
  );
}
