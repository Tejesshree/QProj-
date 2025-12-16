export function buildPipelineConfig(nodes, edges) {
    if (!nodes.length) throw new Error("No nodes in pipeline");
  
    // --- step 1: index nodes by id ---
    const map = {};
    nodes.forEach((n) => (map[n.id] = n));
  
    // --- step 2: find start (dataset) and end (metrics) ---
    const datasetNode = nodes.find(n => n.type === "datasetNode");
    const metricsNode = nodes.find(n => n.type === "metricsNode");
  
    if (!datasetNode) throw new Error("Missing Dataset node");
    if (!metricsNode) throw new Error("Missing Metrics node");
  
    // --- step 3: topological sort functionality ---
    function findNext(nodeId) {
      const e = edges.find(ed => ed.source === nodeId);
      return e ? map[e.target] : null;
    }
  
    let fmNode   = findNext(datasetNode.id);
    let ansNode  = fmNode ? findNext(fmNode.id) : null;
    let optNode  = ansNode ? findNext(ansNode.id) : null;
    let metNode  = optNode ? findNext(optNode.id) : null;
  
    if (!fmNode || !ansNode || !optNode || !metNode) {
      throw new Error("Pipeline is not fully connected: Dataset → FM → Ansatz → Optimizer → Metrics");
    }
  
    // --- step 4: assemble final JSON ---
    return {
      dataset: datasetNode.data.config || {},
      model: {
        fm_type: fmNode.data.config?.fm_type || "zz_feature_map",
        ansatz_type: ansNode.data.config?.ansatz_type || "real_amp_ansatz",
        layers: ansNode.data.config?.layers || 2,
        entanglement: fmNode.data.config?.entanglement || "linear"
      },
      training: optNode.data.config || {},
      metrics: metNode.data.config || {}
    };
  }
  
