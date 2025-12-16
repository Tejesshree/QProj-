import numpy as np
from qml.qmlcir.binding import build_full_model_circuit
from qml.qmlcir.expectation import (
    prob_qubit_one_from_counts,
    expectation_z_single_qubit,
)
from simulator import simulator
from qml.qmlcir.circuit_visualizer import summarize_circuit


def run_dataset_forward_pass(
    X,            # list of feature vectors, each list[float] length = n_qubits
    y,            # list of labels (0/1 or real target)
    fm_type,      # e.g. "ry_feature_map"
    ansatz_type,  # e.g. "hea_ansatz"
    n_layers=1,
    ansatz_params=None,
    visualize_first_sample=True,
    fm_entanglement="linear"
):
    """
    Returns:
      preds_prob1: list of probability that last qubit was measured as 1
      preds_expectationZ: list of <Z> on last qubit
      labels: original y (as passed in)
      ansatz_params_out: the params actually used during this pass
    """

    preds_prob1 = []
    preds_expectationZ = []

    ansatz_params_out = ansatz_params  # will get filled on first build

    for idx, (features, label) in enumerate(zip(X, y)):

        sample_config = {
            "type": fm_type,
            "n_qubits": len(features),
            "data": features,
            "entanglement": fm_entanglement
        }

        ansatz_config = {
            "type": ansatz_type,
            "n_layers": n_layers
        }

        circuit, used_params = build_full_model_circuit(
            sample_config,
            ansatz_config,
            ansatz_params=ansatz_params_out,
            show_parts=(idx == 0)
        )

        ansatz_params_out = used_params  # keep latest params
        state, clbits, metrics = simulator.run_circuit(circuit)

        if idx == 0:  # keep a copy of first sample’s circuit data
            first_state = state
            first_clbits = clbits
            first_circuit = circuit

        n_qubits = len(circuit.qubits)
        last_qid = circuit.qubits[-1]["id"]      # "q2"
        last_cid = "c" + last_qid[1:]            # "c2"

        # MODEL OUTPUT 1: probability(qubit_last = 1)
        p1 = prob_qubit_one_from_counts(clbits, last_cid)
        preds_prob1.append(p1)

        # MODEL OUTPUT 2: expectation <Z> of last qubit
        expZ = expectation_z_single_qubit(state, n_qubits - 1, n_qubits)
        preds_expectationZ.append(expZ)

        '''if visualize_first_sample and idx == 0:
            print("\n=== SAMPLE 0 CIRCUIT PREVIEW ===")
            print(summarize_circuit(circuit))
            print("\n=== SAMPLE 0 METRICS ===")
            metrics.summary()
            print("===============================")'''

    # 👇 Return AFTER the loop (process all samples)
    return {
        "labels": y,
        "preds_prob1": preds_prob1,
        "preds_expectationZ": preds_expectationZ,
        "ansatz_params_out": ansatz_params_out,
        # optional debug fields:
        "first_state": first_state if "first_state" in locals() else None,
        "first_clbits": first_clbits if "first_clbits" in locals() else None,
        "first_state_circuit": first_circuit if "first_circuit" in locals() else None,
    }
