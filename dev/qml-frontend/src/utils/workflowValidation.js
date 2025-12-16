/**
 * Workflow Validation Utility
 * Validates that the QML pipeline follows the correct node order:
 * Dataset → Feature Map → Ansatz → Optimizer
 */

/**
 * Validates the workflow order in the pipeline
 * @param {Array} nodes - Array of nodes in the pipeline
 * @param {Array} edges - Array of edges connecting nodes
 * @returns {Object} { valid: boolean, error: string|null }
 */
export function validateWorkflowOrder(nodes, edges) {
  // Define required node types in correct order
  const requiredNodeTypes = ["datasetNode", "featureMapNode", "ansatzNode", "optimizerNode"];
  const nodeTypeLabels = {
    datasetNode: "Dataset",
    featureMapNode: "Feature Map",
    ansatzNode: "Ansatz",
    optimizerNode: "Optimizer"
  };

  // ✅ Check 1: All required nodes exist
  for (const nodeType of requiredNodeTypes) {
    const node = nodes.find((n) => n.type === nodeType);
    if (!node) {
      return {
        valid: false,
        error: `❌ Missing ${nodeTypeLabels[nodeType]} node. Required workflow: Dataset → FM → Ansatz → Optimizer`
      };
    }
  }

  // ✅ Check 2: All required nodes are connected in sequence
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

  // ✅ Check 3: No invalid edges (backward edges or skipped nodes)
  for (const edge of edges) {
    const sourceNode = nodes.find((n) => n.id === edge.source);
    const targetNode = nodes.find((n) => n.id === edge.target);
    
    if (sourceNode && targetNode) {
      const sourceIndex = expectedSequence.indexOf(sourceNode.type);
      const targetIndex = expectedSequence.indexOf(targetNode.type);
      
      // Only allow edges between consecutive nodes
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

/**
 * Test cases for workflow validation
 * Each test case returns { name, nodes, edges, expectedValid, expectedError }
 */
export const workflowValidationTests = [
  {
    name: "Valid workflow: All nodes in correct order",
    expectedValid: true,
    expectedError: null,
    nodes: [
      { id: "ds_1", type: "datasetNode", position: { x: 0, y: 0 }, data: {} },
      { id: "fm_1", type: "featureMapNode", position: { x: 100, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      { source: "ds_1", target: "fm_1" },
      { source: "fm_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
    ]
  },
  {
    name: "Missing node: No Feature Map",
    expectedValid: false,
    expectedError: "Missing Feature Map",
    nodes: [
      { id: "ds_1", type: "datasetNode", position: { x: 0, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      { source: "ds_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
    ]
  },
  {
    name: "Missing node: No Dataset",
    expectedValid: false,
    expectedError: "Missing Dataset",
    nodes: [
      { id: "fm_1", type: "featureMapNode", position: { x: 100, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      { source: "fm_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
    ]
  },
  {
    name: "Missing connection: Dataset not connected to FM",
    expectedValid: false,
    expectedError: "Missing connection",
    nodes: [
      { id: "ds_1", type: "datasetNode", position: { x: 0, y: 0 }, data: {} },
      { id: "fm_1", type: "featureMapNode", position: { x: 100, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      // Missing: ds_1 -> fm_1
      { source: "fm_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
    ]
  },
  {
    name: "Invalid workflow order: Backward edge (Ansatz → Dataset)",
    expectedValid: false,
    expectedError: "Invalid workflow order",
    nodes: [
      { id: "ds_1", type: "datasetNode", position: { x: 0, y: 0 }, data: {} },
      { id: "fm_1", type: "featureMapNode", position: { x: 100, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      { source: "ds_1", target: "fm_1" },
      { source: "fm_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
      { source: "ans_1", target: "ds_1" }, // Invalid backward edge
    ]
  },
  {
    name: "Invalid workflow order: Skipping node (Dataset → Ansatz)",
    expectedValid: false,
    expectedError: "Invalid workflow order",
    nodes: [
      { id: "ds_1", type: "datasetNode", position: { x: 0, y: 0 }, data: {} },
      { id: "fm_1", type: "featureMapNode", position: { x: 100, y: 0 }, data: {} },
      { id: "ans_1", type: "ansatzNode", position: { x: 200, y: 0 }, data: {} },
      { id: "opt_1", type: "optimizerNode", position: { x: 300, y: 0 }, data: {} },
    ],
    edges: [
      { source: "ds_1", target: "ans_1" }, // Invalid: skips Feature Map
      { source: "fm_1", target: "ans_1" },
      { source: "ans_1", target: "opt_1" },
    ]
  }
];

/**
 * Run all validation tests
 * @returns {Array} Results of each test
 */
export function runValidationTests() {
  return workflowValidationTests.map(testCase => {
    const result = validateWorkflowOrder(testCase.nodes, testCase.edges);
    const passed = result.valid === testCase.expectedValid && 
                   (testCase.expectedError === null || result.error?.includes(testCase.expectedError));
    
    return {
      ...testCase,
      passed,
      actualResult: result
    };
  });
}
