import time
import qmlroot.simulator.gates as gates
from qmlroot.simulator.SimulationMetrics import SimulationMetrics
from qmlroot.simulator.operations import (
    init_state,
    apply_gate
)

def run_circuit(circuit, enable_metrics=True):
    n_qubits = len(circuit.qubits)
    clbits = {r["id"]: None for r in circuit.classical_registers}

    metrics = SimulationMetrics()
    if enable_metrics:
        metrics.start(n_qubits)
        
    state = init_state(n_qubits)
    if metrics: 
        metrics.set_state(state)
    
    for op in circuit.components:
        g_type = op["type"]
        g_start_time = time.time()

        if g_type == "Measurement":
            r_idx = op["classical_output_register"][0]
            targets = [q["index"] for q in circuit.qubits if q["id"] in op["qubit_targets"]]

            hist = gates.m_shots(state, targets, 1024)
            clbits[r_idx] = hist
        else:
            gate = gates.GATE_MAP[g_type]
            targets = [q["index"] for q in circuit.qubits if q["id"] in op["qubit_targets"]]
            
            if callable(gate) and "parameters" in op and op["parameters"]:
                params = op["parameters"]

                if g_type in ["RX", "RY", "RZ", "Controlled-RX", "Controlled-RY", "Controlled-RZ"]:
                    theta = params.get("theta", 0.0)
                    g_matrix = gate(theta)
                elif g_type == "U3":
                    theta = params.get("theta", 0.0)
                    phi = params.get("phi", 0.0)
                    lam = params.get("lambda", params.get("lam", 0.0))
                    g_matrix = gate(theta, phi, lam)
                elif g_type == "U2":
                    phi = params.get("phi", 0.0)
                    lam = params.get("lambda", params.get("lam", 0.0))
                    g_matrix = gate(phi, lam)
                elif g_type == "U1":
                    lam = params.get("lambda", params.get("lam", 0.0))
                    g_matrix = gate(lam)
                else:
                    g_matrix = gate

                state = apply_gate(state, g_matrix, targets, n_qubits)
            else:
                state = apply_gate(state, gate, targets, n_qubits)

        if enable_metrics:
            gate_time = time.time() - g_start_time
            metrics.record_gate(g_type, gate_time)  # Record timing
            metrics.record_memory()

    if enable_metrics:
        metrics.summary()
        metrics.avg_memory = sum(metrics.memory_usage) / len(metrics.memory_usage) if metrics.memory_usage else 0
        metrics.max_memory = max(metrics.memory_usage) if metrics.memory_usage else 0
    
    return state, clbits, metrics if enable_metrics else None
