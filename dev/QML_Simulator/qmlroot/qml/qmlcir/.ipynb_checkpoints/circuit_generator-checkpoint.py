# qmlroot/qml/qmlcir/circuit_generator.py
from qmlroot.CircuitObject import CircuitObject
from qmlroot.qml.qmlcir.feature_maps import (
    build_feature_map_ry,
    build_feature_map_z,
    build_feature_map_zz,
    build_feature_map_pauli,
)
from qmlroot.qml.qmlcir.ansatz_builders import (
    build_ansatz_hwe,
    build_ansatz_real_amp,
)

def generate_circuit(config):
    """
    Universal circuit generator.
    Config Example:
    {
        "mode": "feature_map" or "ansatz",
        "type": "ry_feature_map",
        "n_qubits": 3,
        "data": [...],
        "n_layers": 2,
        "params": {...}
    }
    """
    mode = config.get("mode")
    ctype = config.get("type")

    if mode == "feature_map":
        if ctype == "ry_feature_map":
            return build_feature_map_ry(config)
        elif ctype == "z_feature_map":
            return build_feature_map_z(config)
        elif ctype == "zz_feature_map":
            return build_feature_map_zz(config)
        elif ctype == "pauli_feature_map":
            return build_feature_map_pauli(config)
        else:
            raise ValueError(f"Unknown feature map type: {ctype}")

    elif mode == "ansatz":
        if ctype == "hea_ansatz":
            return build_ansatz_hwe(config)
        elif ctype == "real_amp_ansatz":
            return build_ansatz_real_amp(config)
        else:
            raise ValueError(f"Unknown ansatz type: {ctype}")

    else:
        raise ValueError("Mode must be 'feature_map' or 'ansatz'")
