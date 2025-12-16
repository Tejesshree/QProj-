import time
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qmlroot.CircuitObject import CircuitObject
from qmlroot.simulator.simulator import run_circuit

def run_json_benchmark():
    """Run benchmark using pre-created JSON circuit descriptors"""
    print("===== QML SIMULATOR SCALING BENCHMARK (JSON-based) =====\n")
    
    benchmark_dir = os.path.join(os.path.dirname(__file__), 'circ_desc')
    results = []
    
    # Test from 3 to 12 qubits
    for n_qubits in range(3, 13):
        json_file = os.path.join(benchmark_dir, f'scaling_{n_qubits}q.json')
        
        if not os.path.exists(json_file):
            print(f"Stopping - no benchmark circuit for {n_qubits} qubits")
            break
            
        print(f"Testing {n_qubits} qubits...", end=" ")
        
        try:
            # Load the JSON descriptor directly
            with open(json_file, 'r') as f:
                descriptor = json.load(f)
            
            # Create circuit object directly from JSON (no code generation needed)
            circuit = CircuitObject(descriptor["circuit_name"])
            circuit.qubits = descriptor.get("qubits", [])
            circuit.classical_registers = descriptor.get("classical_registers", [])
            circuit.components = descriptor.get("components", [])
            circuit.connections = descriptor.get("connections", [])
            
            # Time the simulation
            start_time = time.time()
            state_vector, classical_bits, metrics = run_circuit(circuit, enable_metrics=True)
            end_time = time.time()
            
            simulation_time = end_time - start_time
            state_size = 2 ** n_qubits
            
            # Extract memory metrics if available
            avg_memory = metrics.avg_memory if hasattr(metrics, 'avg_memory') else 0
            peak_memory = metrics.max_memory if hasattr(metrics, 'max_memory') else 0
            
            results.append({
                'qubits': n_qubits,
                'time_seconds': simulation_time,
                'state_size': state_size,
                'time_per_amplitude': simulation_time / state_size if state_size > 0 else 0,
                'avg_memory': avg_memory,
                'peak_memory': peak_memory
            })
            
            print(f"Time: {simulation_time:.4f}s, Avg Memory: {avg_memory:.2f} MB")
            
            # Stop if simulation takes too long
            if simulation_time > 30:
                print(f"Stopping benchmark - {n_qubits} qubits took >30 seconds")
                break
                
        except Exception as e:
            print(f"Error with {n_qubits} qubits: {e}")
            import traceback
            traceback.print_exc()
            break
    
    return results

def print_benchmark_summary(results):
    """Print formatted benchmark results with memory metrics"""
    print("\n" + "="*90)
    print("BENCHMARK SUMMARY")
    print("="*90)
    print(f"{'Qubits':<8} {'Time (s)':<12} {'State Size':<12} {'Time/Amp (μs)':<15} {'Avg Mem (MB)':<15} {'Peak Mem (MB)':<15}")
    print("-"*90)
    
    for result in results:
        time_per_amp_us = result['time_per_amplitude'] * 1e6
        avg_memory = result.get('avg_memory', 0)
        peak_memory = result.get('peak_memory', 0)
        
        print(f"{result['qubits']:<8} {result['time_seconds']:<12.4f} "
              f"{result['state_size']:<12} {time_per_amp_us:<15.4f} "
              f"{avg_memory:<15.2f} {peak_memory:<15.2f}")
    
    # Scaling analysis
    if len(results) > 1:
        print("\nSCALING ANALYSIS:")
        for i in range(1, len(results)):
            time_ratio = results[i]['time_seconds'] / results[i-1]['time_seconds']
            
            # Calculate memory ratios (handle division by zero)
            avg_mem_prev = max(results[i-1].get('avg_memory', 0.1), 0.1)  # Avoid division by zero
            avg_mem_curr = max(results[i].get('avg_memory', 0.1), 0.1)
            avg_memory_ratio = avg_mem_curr / avg_mem_prev
            
            peak_mem_prev = max(results[i-1].get('peak_memory', 0.1), 0.1)
            peak_mem_curr = max(results[i].get('peak_memory', 0.1), 0.1)
            peak_memory_ratio = peak_mem_curr / peak_mem_prev
            
            expected_time_ratio = 2.0
            time_deviation = abs(time_ratio - expected_time_ratio) / expected_time_ratio * 100
            
            print(f"{results[i-1]['qubits']}→{results[i]['qubits']}: "
                  f"Time ×{time_ratio:.2f} (exp ×{expected_time_ratio}, dev: {time_deviation:.1f}%), "
                  f"AvgMem ×{avg_memory_ratio:.2f}, PeakMem ×{peak_memory_ratio:.2f}")

def print_detailed_analysis(results):
    """Additional analysis of the results"""
    print("\n" + "="*60)
    print("DETAILED ANALYSIS")
    print("="*60)
    
    if len(results) < 2:
        return
    
    # Find when true exponential scaling starts 
    # Time multiplier to consider as "true scaling"
    scaling_threshold = 1.5
    for i in range(1, len(results)):
        time_ratio = results[i]['time_seconds'] / results[i-1]['time_seconds']
        if time_ratio >= scaling_threshold:
            print(f"Exponential scaling becomes significant at {results[i]['qubits']} qubits "
                  f"(Time ratio: {time_ratio:.2f})")
            break
    
    # Memory analysis
    base_memory = results[0].get('avg_memory', 0)
    max_memory = max(r.get('avg_memory', 0) for r in results)
    memory_increase = ((max_memory - base_memory) / base_memory * 100) if base_memory > 0 else 0
    
    print(f"Memory increase from {results[0]['qubits']} to {results[-1]['qubits']} qubits: "
          f"{memory_increase:.1f}% (Baseline: {base_memory:.1f}MB)")
    
    # Efficiency analysis
    print("\nEfficiency (lower is better):")
    for result in results:
        efficiency = result['time_seconds'] / result['state_size'] * 1e6  # μs per amplitude
        print(f"  {result['qubits']} qubits: {efficiency:.2f} μs/amplitude")

if __name__ == "__main__":
    results = run_json_benchmark()
    print_benchmark_summary(results)
    print_detailed_analysis(results)