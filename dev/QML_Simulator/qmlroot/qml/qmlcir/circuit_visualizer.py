# qmlroot/qml/qmlcir/circuit_visualizer.py

def summarize_circuit(circuit, max_ops=30):
    """
    Return a string summary of the circuit:
    - qubits
    - first N ops
    - how many ops total
    """
    lines = []
    lines.append(f"[Circuit] name={circuit.name}")
    lines.append(f"  qubits: {[q['id'] for q in circuit.qubits]}")
    lines.append(f"  classical: {[c['id'] for c in circuit.classical_registers]}")
    lines.append(f"  total ops: {len(circuit.components)}")
    lines.append("  preview ops:")
    for i, op in enumerate(circuit.components[:max_ops]):
        t = op["type"]
        qs = ",".join(op["qubit_targets"])
        if "parameters" in op and op["parameters"]:
            lines.append(f"    {i}: {t}({op['parameters']}) -> [{qs}]")
        else:
            lines.append(f"    {i}: {t} -> [{qs}]")
    if len(circuit.components) > max_ops:
        lines.append(f"    ... (+{len(circuit.components)-max_ops} more)")
    return "\n".join(lines)
