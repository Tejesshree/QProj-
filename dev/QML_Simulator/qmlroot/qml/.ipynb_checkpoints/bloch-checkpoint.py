# --- Import ---
from qiskit import QuantumCircuit
from qiskit.visualization import plot_bloch_multivector
from qiskit.quantum_info import Statevector
import matplotlib.pyplot as plt

# --- Helper function to show rotation effect ---
def show_rotation(axis, angle_deg):
    angle_rad = angle_deg * 3.14159 / 180  # convert to radians

    qc = QuantumCircuit(1)
    if axis.upper() == 'X':
        qc.rx(angle_rad, 0)
    elif axis.upper() == 'Y':
        qc.ry(angle_rad, 0)
    elif axis.upper() == 'Z':
        qc.rz(angle_rad, 0)
    
    # get final statevector
    state = Statevector.from_instruction(qc)
    print(f"{axis}-axis rotation by {angle_deg}° → statevector:")
    print(state.data.round(3))
    return state

# --- Visualize rotations for each axis ---
angles = [45, 90, 180]

fig, axs = plt.subplots(3, len(angles), figsize=(12, 8))

for row, axis in enumerate(['X', 'Y', 'Z']):
    for col, ang in enumerate(angles):
        st = show_rotation(axis, ang)
        plot_bloch_multivector(st, ax=axs[row][col])
        axs[row][col].set_title(f"R{axis}({ang}°)")

plt.tight_layout()
plt.show()
