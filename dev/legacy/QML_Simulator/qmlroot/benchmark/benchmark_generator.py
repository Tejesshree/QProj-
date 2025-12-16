import json
import os

def generate_ghz_circuit(n_qubits):
    """Generate n-qubit GHZ circuit JSON"""
    circuit = {
        "circuit_name": f"Scaling Benchmark {n_qubits}Q",
        "qubits": [{"id": f"q{i}", "index": i} for i in range(n_qubits)],
        "classical_registers": [{"id": f"r{i}", "index": i} for i in range(n_qubits)],
        "components": [
            {"id": "h0", "type": "Hadamard", "qubit_targets": ["q0"], "parameters": {}}
        ],
        "connections": []
    }
    
    # Add CNOT gates
    for i in range(n_qubits - 1):
        circuit["components"].append({
            "id": f"cx{i}{i+1}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{i+1}"],
            "control_qubit": [f"q{i}"],
            "target_qubit": [f"q{i+1}"],
            "parameters": {}
        })
    
    # Add measurement
    circuit["components"].append({
        "id": "m0",
        "type": "Measurement",
        "qubit_targets": [f"q{i}" for i in range(n_qubits)],
        "classical_output_register": ["r0"]
    })
    
    # Add connections
    circuit["connections"].append({
        "source": "h0", "source_port": "out", "target": "cx01", "target_port": "in"
    })
    
    for i in range(n_qubits - 2):
        circuit["connections"].append({
            "source": f"cx{i}{i+1}", "source_port": "out", 
            "target": f"cx{i+1}{i+2}", "target_port": "in"
        })
    
    circuit["connections"].append({
        "source": f"cx{n_qubits-2}{n_qubits-1}", "source_port": "out", 
        "target": "m0", "target_port": "in"
    })
    
    return circuit

def generate_all_benchmarks():
    """Generate benchmark circuits from 3 to 12 qubits"""
    circuits_dir = os.path.join(os.path.dirname(__file__), 'circ_desc')
    os.makedirs(circuits_dir, exist_ok=True)
    
    for n in range(3, 13):
        circuit = generate_ghz_circuit(n)
        filename = os.path.join(circuits_dir, f'scaling_{n}q.json')
        
        with open(filename, 'w') as f:
            json.dump(circuit, f, indent=4)
        
        print(f"Generated {n}-qubit benchmark circuit: {filename}")

if __name__ == "__main__":
    generate_all_benchmarks()