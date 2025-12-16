from copy import deepcopy
from qml.qmlcir.circuit_visualizer import summarize_circuit
from qml.qmlcir.text_circuit_drawer import draw_ascii_circuit

from qml.qmlcir.feature_maps import (
    build_feature_map_ry,
    build_feature_map_z,
    build_feature_map_zz,
    build_feature_map_pauli,
    build_feature_map_angle,
)

from qml.qmlcir.ansatz_builders import (
    append_ansatz_hwe,
    append_ansatz_real_amp,
    append_ansatz_twolocal,
)
from CircuitObject import CircuitObject


def build_full_model_circuit(
    sample_config,
    ansatz_config,
    ansatz_params=None,
    show_parts=False
):
    """
    Returns:
      full_circuit: feature_map ∘ ansatz ∘ measurement
      used_params: dict of ansatz parameters
    """

    # ---------- 1. build FEATURE MAP (encoding layer) ----------
    fm_type = sample_config["type"]

    if fm_type == "ry_feature_map":
        feature_map_only = build_feature_map_ry(sample_config)
        feature_map_only.name = "RY_FeatureMap"
    elif fm_type == "z_feature_map":
        feature_map_only = build_feature_map_z(sample_config)
        feature_map_only.name = "Z_FeatureMap"
    elif fm_type == "zz_feature_map":
        feature_map_only = build_feature_map_zz(sample_config)
        feature_map_only.name = "ZZ_FeatureMap"
    elif fm_type == "pauli_feature_map":
        feature_map_only = build_feature_map_pauli(sample_config)
        feature_map_only.name = "Pauli_FeatureMap"
    elif fm_type == "angle_feature_map":
        feature_map_only = build_feature_map_angle(sample_config)
        feature_map_only.name = "Angle_FeatureMap"
    else:
        raise ValueError(f"Unknown feature map {fm_type}")

    # strip out measurement from the feature map stage,
    # because measurement should only happen at the very end
    feature_map_only.components = [
        comp for comp in feature_map_only.components
        if comp["type"] != "Measurement"
    ]

    # ---------- 2. build ANSATZ on a fresh empty circuit ----------
    # IMPORTANT:
    # we DO NOT append to feature_map_only here,
    # otherwise the ansatz circuit would "inherit" encoding gates.
    n_qubits = len(feature_map_only.qubits)
    ansatz_only = CircuitObject(name="Ansatz_Circuit")
    for i in range(n_qubits):
        ansatz_only.qubits.append({"id": f"q{i}", "index": i})
        ansatz_only.classical_registers.append({"id": f"c{i}", "index": i})


    ansatz_type = ansatz_config["type"]
    if ansatz_type == "hea_ansatz":
        ansatz_only, used_params = append_ansatz_hwe(
            ansatz_only,
            n_layers=ansatz_config.get("n_layers", 2),
            params=ansatz_params
        )
        ansatz_only.name = "HEA_Ansatz"
    elif ansatz_type == "real_amp_ansatz":
        ansatz_only, used_params = append_ansatz_real_amp(
            ansatz_only,
            n_layers=ansatz_config.get("n_layers", 2),
            params=ansatz_params
        )
        ansatz_only.name = "RealAmplitude_Ansatz"
    elif ansatz_type == "twolocal_ansatz":
        ansatz_only, used_params = append_ansatz_twolocal(
            ansatz_only,
            n_layers=ansatz_config.get("n_layers", 2),
            rotation_gates=ansatz_config.get("rotation_gates", "RY"),
            entanglement_gate=ansatz_config.get("entanglement_gate", "CX"),
            entanglement_pattern=ansatz_config.get("entanglement_pattern", "linear"),
            params=ansatz_params
        )
        ansatz_only.name = "TwoLocal_Ansatz"
    else:
        raise ValueError(f"Unknown ansatz {ansatz_type}")

    # ---------- 3. DEBUG PRINT (optional pretty dump) ----------
    '''if show_parts:
        print("\n=== FEATURE MAP CIRCUIT ===")
        print(draw_ascii_circuit(feature_map_only))
        print(summarize_circuit(feature_map_only))

        print("\n=== ANSATZ CIRCUIT ===")
        print(draw_ascii_circuit(ansatz_only))
        print(summarize_circuit(ansatz_only))'''

    # ---------- 4. MERGE BOTH into final circuit ----------
    # final circuit starts as a deep copy of the feature map
    full_circuit = deepcopy(feature_map_only)
    full_circuit.name = f"{feature_map_only.name}+{ansatz_only.name}"

    # then extend with ansatz gates
    full_circuit.components.extend(deepcopy(ansatz_only.components))

    # add final measurement on all qubits
    for q in full_circuit.qubits:
        qid = q["id"]        # e.g. "q2"
        cid = "c" + qid[1:]  # -> "c2"
        full_circuit.components.append({
            "id": f"M_{qid}",
            "type": "Measurement",
            "qubit_targets": [qid],
            "classical_output_register": [cid],
        })

    return full_circuit, used_params
