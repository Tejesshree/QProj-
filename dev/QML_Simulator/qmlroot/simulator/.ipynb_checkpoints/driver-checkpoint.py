#!/usr/bin/env python3
import sys
import importlib
import os

# Custom modules
#from qmlroot.transpiler.transpiler import QASM3Transpiler
from qmlroot.simulator.simulator import run_circuit

def main():
    if len(sys.argv) < 2:
        print("Usage: python qmlroot.simulator.driver <module_path>")
        print("Example: python qmlroot.simulator.driver qmlroot.circ_obj.ghz_state_generator")
        sys.exit(1)

    module_name = sys.argv[1]

    try:
        circuit_module = importlib.import_module(module_name)
    except ModuleNotFoundError as e:
        print(f"Error: Module '{module_name}' not found.")
        sys.exit(1)

    if not hasattr(circuit_module, "circuit"):
        print(f"Error: Module '{module_name}' has no attribute 'circuit'")
        sys.exit(1)

    circuit = getattr(circuit_module, "circuit")
    
    state_vector, classical_bits, metrics = run_circuit(circuit)
    print(f"\n\n===== SIMULATION RESULTS =====\n")
    print(f"State vector:\n", state_vector)
    print("Measured classical bits:", classical_bits)
    
    '''
    # Draw DAG / visualization
    base_name = circuit.baseName()
    png_file = f"qmlroot/png_dir/{base_name}_dag.png"
    circuit.drawCustom(png_file)
    print(f"Circuit DAG saved to {png_file}")

    # Convert to Qiskit (optional)
    qc = circuit.toQiskit()
    print("\nQiskit QuantumCircuit:\n", qc)

    # Convert to OpenQASM 3.0
    transpiler = QASM3Transpiler(circuit)
    oq3 = transpiler.transpile()
    print("\nOpenQASM 3.0:\n", oq3)
    '''

if __name__ == "__main__":
    main()