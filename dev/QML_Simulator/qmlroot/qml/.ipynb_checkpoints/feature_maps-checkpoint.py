# qmlroot/qml/feature_maps.py
import math
from typing import List, Tuple
from qmlroot.CircuitObject import CircuitObject

# ---------- helpers ----------
def _new_circuit(name: str, n: int) -> CircuitObject:
    c = CircuitObject(name)
    for i in range(n):
        c.qubits.append({"id": f"q{i}", "index": i})
        c.classical_registers.append({"id": f"r{i}", "index": i})
    return c

def _add_rzz_via_cnot_rz(circ: CircuitObject, qi: int, qj: int, theta: float):
    """RZZ(theta) ~ CX(i->j) ; RZ_j(theta) ; CX(i->j) (global phase ignored)"""
    cid = f"{qi}_{qj}"
    circ.components.append({
        "id": f"CX_in_{cid}",
        "type": "Controlled-NOT",
        "qubit_targets": [f"q{qi}", f"q{qj}"],
        "control_qubit": [f"q{qi}"],
        "target_qubit": [f"q{qj}"],
        "parameters": {},
    })
    circ.components.append({
        "id": f"RZ_{cid}",
        "type": "RZ",
        "qubit_targets": [f"q{qj}"],
        "parameters": {"theta": float(theta)},
    })
    circ.components.append({
        "id": f"CX_out_{cid}",
        "type": "Controlled-NOT",
        "qubit_targets": [f"q{qi}", f"q{qj}"],
        "control_qubit": [f"q{qi}"],
        "target_qubit": [f"q{qj}"],
        "parameters": {},
    })

# ---------- Builder A: fixed-angle RZZ on your custom pairs ----------
def build_wine_featuremap_circuit(
    features_norm01: List[float],
    angle_scale: float = math.pi,
    rzz_theta: float = math.pi/4.0,
) -> CircuitObject:
    """
    Your earlier custom FM:
      - RY(angle_scale * x_i) on each qubit i (x_i in [0,1])
      - RZZ(rzz_theta) on custom pairs via CX-RZ-CX
    Pairs: (0,1), (0,2), (0,3), (3,4), (5,7), (6,7)
    """
    n = 8
    assert len(features_norm01) >= n, "Need at least 8 normalized features"
    c = _new_circuit("wine_featuremap_fixed_rzz", n)

    # local encoders
    for i in range(n):
        theta = angle_scale * float(features_norm01[i])
        c.components.append({
            "id": f"RY_{i}",
            "type": "RY",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": theta},
        })

    # entanglers
    pairs: List[Tuple[int, int]] = [(0,1),(0,2),(0,3),(3,4),(5,7),(6,7)]
    for (i, j) in pairs:
        _add_rzz_via_cnot_rz(c, i, j, rzz_theta)

    return c

# ---------- Builder B: notebook-equivalent custom map (data-product angles) ----------
def build_wine_featuremap_custom_product(
    feature_angles: List[float],
    pairs_with_sign: List[Tuple[int, int, int]] = (
        (0, 1, +1),
        (0, 2, -1),
        (0, 3, -1),
        (3, 4, -1),
        (5, 7, +1),
        (6, 7, -1),
    ),
) -> CircuitObject:
    """
    Qiskit-notebook equivalent:
      - RY(theta_i) on each qubit i (theta_i already radians, e.g., norm01*pi)
      - For (i,j,sign): CX(i->j); RZ(sign * 2*theta_i*theta_j) on j; CX(i->j)
    """
    n = 8
    assert len(feature_angles) >= n, "Need 8 angles (radians)"
    c = _new_circuit("wine_featuremap_custom_product", n)

    # local encoders
    for i in range(n):
        c.components.append({
            "id": f"RY_{i}",
            "type": "RY",
            "qubit_targets": [f"q{i}"],
            "parameters": {"theta": float(feature_angles[i])},
        })

    # data-dependent entanglers
    for (i, j, sign) in pairs_with_sign:
        c.components.append({
            "id": f"CX_in_{i}_{j}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"],
            "control_qubit": [f"q{i}"],
            "target_qubit": [f"q{j}"],
            "parameters": {},
        })
        prod_angle = float(sign) * 2.0 * float(feature_angles[i]) * float(feature_angles[j])
        c.components.append({
            "id": f"RZ_{i}_{j}",
            "type": "RZ",
            "qubit_targets": [f"q{j}"],
            "parameters": {"theta": prod_angle},
        })
        c.components.append({
            "id": f"CX_out_{i}_{j}",
            "type": "Controlled-NOT",
            "qubit_targets": [f"q{i}", f"q{j}"],
            "control_qubit": [f"q{i}"],
            "target_qubit": [f"q{j}"],
            "parameters": {},
        })

    return c
# (control i, target j, sign); RZ on target j between the two CXs
DEFAULT_PAIRS_WITH_SIGN: List[Tuple[int,int,int]] = [
    (0,1,+1), (0,2,-1), (0,3,-1),
    (3,4,-1), (5,7,+1), (6,7,-1),
]

def build_custom_product_circuitobject(
    thetas_rad: List[float],
    pairs_with_sign: List[Tuple[int,int,int]] = None,
    name: str = "custom_product"
) -> CircuitObject:
    """
    Build a CircuitObject implementing:
      - RY(theta_i) on each qubit i
      - For (i, j, s): CX(i->j); RZ(s * 2 * theta_i * theta_j) on j; CX(i->j)

    All angles are radians. NO degree conversion.
    """
    pairs = pairs_with_sign or DEFAULT_PAIRS_WITH_SIGN
    n = len(thetas_rad)

    c = CircuitObject(name)
    # allocate n qubits (q0..q{n-1}) and n classical regs (r0..r{n-1}) for optional measure
    for qi in range(n):
        c.qubits.append({'id': f'q{qi}', 'index': qi})
        c.classical_registers.append({'id': f'r{qi}', 'index': qi})

    # Local encoders
    for qi, th in enumerate(thetas_rad):
        cid = f"ry_{qi}"
        c.components.append({
            'id': cid, 'type': 'RY',
            'qubit_targets': [f'q{qi}'],
            'parameters': {'theta': float(th)}
        })

    # Data-dependent entanglers
    for (i, j, s) in pairs:
        if i >= n or j >= n:
            continue
        # CX(i->j)
        cx1 = f"cx_{i}_{j}_a"
        c.components.append({
            'id': cx1, 'type': 'Controlled-NOT',
            'qubit_targets': [f'q{i}', f'q{j}'],
            'control_qubit': [f'q{i}'],
            'target_qubit': [f'q{j}'],
            'parameters': {}
        })
        # RZ on target j with angle = s * 2 * theta_i * theta_j
        rz = f"rz_{i}_{j}"
        ang = float(s) * 2.0 * float(thetas_rad[i]) * float(thetas_rad[j])
        c.components.append({
            'id': rz, 'type': 'RZ',
            'qubit_targets': [f'q{j}'],
            'parameters': {'theta': ang}
        })
        # CX(i->j)
        cx2 = f"cx_{i}_{j}_b"
        c.components.append({
            'id': cx2, 'type': 'Controlled-NOT',
            'qubit_targets': [f'q{i}', f'q{j}'],
            'control_qubit': [f'q{i}'],
            'target_qubit': [f'q{j}'],
            'parameters': {}
        })

    # (optional) add measurements if you want classical outputs later
    # meas = {'id':'m_all','type':'Measurement','qubit_targets':[f'q{k}' for k in range(n)],
    #         'classical_output_register':[f'r{k}' for k in range(n)]}
    # c.components.append(meas)

    # naive connections in time order (optional – simulator doesn’t require explicit edges)
    for a, b in zip(c.components, c.components[1:]):
        c.connections.append({'source': a['id'], 'source_port': 'out', 'target': b['id'], 'target_port': 'in'})

    return c