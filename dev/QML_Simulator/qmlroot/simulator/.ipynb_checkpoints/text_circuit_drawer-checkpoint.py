def draw_ascii_circuit(circuit):
    """
    Produce a compact ASCII visualization of the circuit.
    """
    n_qubits = len(circuit.qubits)
    lines = [f"q{i}: " for i in range(n_qubits)]

    for op in circuit.components:
        gtype = op["type"]
        targets = [q["index"] for q in circuit.qubits if q["id"] in op["qubit_targets"]]

        # mark operation on each qubit line
        for i in range(n_qubits):
            if i in targets:
                if gtype in ["Controlled-NOT", "CX"]:
                    symbol = "■" if i == targets[0] else "X"
                else:
                    symbol = gtype[0]  # first letter (H, R, M, etc.)
                lines[i] += f"─{symbol}─"
            else:
                lines[i] += "───"

    return "\n".join(lines)
