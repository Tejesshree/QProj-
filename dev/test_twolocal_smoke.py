#!/usr/bin/env python3
"""
Smoke test for TwoLocal ansatz implementation.
Tests the builder in isolation to verify circuit structure and parameter count.
"""

import sys
import os

# Add qmlroot to path so we can import qml modules
qmlroot_path = os.path.join(os.path.dirname(__file__), 'QML_Simulator', 'qmlroot')
sys.path.insert(0, qmlroot_path)

from qml.qmlcir.ansatz_builders import append_ansatz_twolocal
from CircuitObject import CircuitObject

def test_twolocal_basic():
    """Test basic TwoLocal with single RY rotation."""
    print("\n=== Test 1: Single RY Rotation, Linear Entanglement ===")
    
    # Create a simple circuit with 3 qubits
    circuit = CircuitObject("test_circuit")
    circuit.qubits = [{"id": f"q{i}", "index": i} for i in range(3)]
    circuit.classical_registers = [{"id": f"c{i}", "index": i} for i in range(3)]
    circuit.components = []
    
    # Apply TwoLocal with RY + CX linear
    circuit, params = append_ansatz_twolocal(
        circuit,
        n_layers=2,
        rotation_gates="RY",
        entanglement_gate="CX",
        entanglement_pattern="linear"
    )
    
    print(f"Number of parameters: {len(params)}")
    print(f"Expected: 3 qubits * 1 rotation gate * 2 layers = 6 params")
    print(f"Actual parameters: {list(params.keys())}")
    
    # Count components
    rotations = [c for c in circuit.components if c["type"] in ["RX", "RY", "RZ"]]
    cx_gates = [c for c in circuit.components if c["type"] == "Controlled-NOT"]
    
    print(f"Number of rotation gates: {len(rotations)} (expected: 6)")
    print(f"Number of CX gates: {len(cx_gates)} (expected: 4 per layer = 4)")
    
    assert len(params) == 6, f"Expected 6 params, got {len(params)}"
    assert len(rotations) == 6, f"Expected 6 rotations, got {len(rotations)}"
    assert len(cx_gates) == 4, f"Expected 4 CX gates, got {len(cx_gates)}"
    print("✓ Test 1 PASSED\n")

def test_twolocal_multi_rotation():
    """Test TwoLocal with multiple rotation gates per layer."""
    print("=== Test 2: RY+RZ Rotations, Pairwise Entanglement ===")
    
    circuit = CircuitObject("test_circuit2")
    circuit.qubits = [{"id": f"q{i}", "index": i} for i in range(4)]
    circuit.classical_registers = [{"id": f"c{i}", "index": i} for i in range(4)]
    circuit.components = []
    
    # Apply TwoLocal with RY+RZ + CX pairwise
    circuit, params = append_ansatz_twolocal(
        circuit,
        n_layers=1,
        rotation_gates=["RY", "RZ"],
        entanglement_gate="CX",
        entanglement_pattern="pairwise"
    )
    
    print(f"Number of parameters: {len(params)}")
    print(f"Expected: 4 qubits * 2 rotation gates * 1 layer = 8 params")
    print(f"Actual parameters: {list(params.keys())}")
    
    # Count components
    rotations = [c for c in circuit.components if c["type"] in ["RX", "RY", "RZ"]]
    cx_gates = [c for c in circuit.components if c["type"] == "Controlled-NOT"]
    
    print(f"Number of rotation gates: {len(rotations)} (expected: 8)")
    print(f"Number of CX gates (pairwise pattern): {len(cx_gates)}")
    # Pairwise for 4 qubits: (0,2), (0,3), (1,3) = 3 pairs per layer
    print(f"Expected CX gates: 3 pairs = 3")
    
    assert len(params) == 8, f"Expected 8 params, got {len(params)}"
    assert len(rotations) == 8, f"Expected 8 rotations, got {len(rotations)}"
    assert len(cx_gates) == 3, f"Expected 3 CX gates, got {len(cx_gates)}"
    print("✓ Test 2 PASSED\n")

def test_twolocal_full_entanglement():
    """Test TwoLocal with full (all-to-all) entanglement."""
    print("=== Test 3: RX Rotation, Full Entanglement ===")
    
    circuit = CircuitObject("test_circuit3")
    n_qubits = 3
    circuit.qubits = [{"id": f"q{i}", "index": i} for i in range(n_qubits)]
    circuit.classical_registers = [{"id": f"c{i}", "index": i} for i in range(n_qubits)]
    circuit.components = []
    
    # Apply TwoLocal with RX + CX full
    circuit, params = append_ansatz_twolocal(
        circuit,
        n_layers=1,
        rotation_gates="RX",
        entanglement_gate="CX",
        entanglement_pattern="full"
    )
    
    print(f"Number of parameters: {len(params)}")
    print(f"Expected: 3 qubits * 1 rotation gate * 1 layer = 3 params")
    
    # Count components
    rotations = [c for c in circuit.components if c["type"] in ["RX", "RY", "RZ"]]
    cx_gates = [c for c in circuit.components if c["type"] == "Controlled-NOT"]
    
    # Full for 3 qubits: (0,1), (0,2), (1,2) = 3 pairs
    print(f"Number of rotation gates: {len(rotations)} (expected: 3)")
    print(f"Number of CX gates (full): {len(cx_gates)} (expected: 3)")
    
    assert len(params) == 3, f"Expected 3 params, got {len(params)}"
    assert len(rotations) == 3, f"Expected 3 rotations, got {len(rotations)}"
    assert len(cx_gates) == 3, f"Expected 3 CX gates, got {len(cx_gates)}"
    print("✓ Test 3 PASSED\n")

def test_twolocal_no_entanglement():
    """Test TwoLocal with no entanglement."""
    print("=== Test 4: RY Rotation, No Entanglement ===")
    
    circuit = CircuitObject("test_circuit4")
    circuit.qubits = [{"id": f"q{i}", "index": i} for i in range(2)]
    circuit.classical_registers = [{"id": f"c{i}", "index": i} for i in range(2)]
    circuit.components = []
    
    # Apply TwoLocal with RY, no entanglement
    circuit, params = append_ansatz_twolocal(
        circuit,
        n_layers=2,
        rotation_gates="RY",
        entanglement_gate="CX",
        entanglement_pattern="none"
    )
    
    print(f"Number of parameters: {len(params)}")
    print(f"Expected: 2 qubits * 1 rotation gate * 2 layers = 4 params")
    
    # Count components
    rotations = [c for c in circuit.components if c["type"] in ["RX", "RY", "RZ"]]
    cx_gates = [c for c in circuit.components if c["type"] == "Controlled-NOT"]
    
    print(f"Number of rotation gates: {len(rotations)} (expected: 4)")
    print(f"Number of CX gates (none): {len(cx_gates)} (expected: 0)")
    
    assert len(params) == 4, f"Expected 4 params, got {len(params)}"
    assert len(rotations) == 4, f"Expected 4 rotations, got {len(rotations)}"
    assert len(cx_gates) == 0, f"Expected 0 CX gates, got {len(cx_gates)}"
    print("✓ Test 4 PASSED\n")

if __name__ == "__main__":
    try:
        test_twolocal_basic()
        test_twolocal_multi_rotation()
        test_twolocal_full_entanglement()
        test_twolocal_no_entanglement()
        
        print("\n" + "="*50)
        print("✓ ALL TESTS PASSED")
        print("="*50)
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
