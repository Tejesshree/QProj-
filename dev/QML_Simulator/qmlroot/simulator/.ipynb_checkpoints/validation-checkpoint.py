import numpy as np

def validate_physics(state, histograms, exp_z, shots=1024, tol=1e-2):
    """
    Performs basic physical-consistency checks on simulator outputs.

    Args:
        state (np.ndarray): final statevector (complex amplitudes)
        histograms (dict): measurement results, e.g. {'c2': {'0': count0, '1': count1}}
        exp_z (float): computed expectation value ⟨Z⟩ on the measured qubit
        shots (int): number of samples used for measurement
        tol (float): tolerance for consistency checks
    """

    print("\n --- Validation Checks (Core Logic) ---")

    # 1. Normalization check
    norm2 = np.vdot(state, state).real
    print(f"‖ψ‖² = {norm2:.12f}")
    if abs(norm2 - 1) > tol:
        print(f"State not normalized (Δ={abs(norm2-1):.3e})")
    else:
        print("State normalization OK")

    # 2. Born rule check (compare amplitude² to measured frequencies)
    # Aggregate histogram of last measured qubit
    key = list(histograms.keys())[-1]
    hist = histograms[key]
    p0_emp = hist.get('0', 0) / shots
    p1_emp = hist.get('1', 0) / shots
    emp = np.array([p0_emp, p1_emp])

    # Theoretical probability for that qubit from statevector
    # Split amplitudes by |0> or |1> on last qubit index
    n = int(np.log2(len(state)))
    prob_theory = np.zeros(2)
    for i, amp in enumerate(state):
        bit = (i >> 0) & 1  # assuming last qubit measured; change index if needed
        prob_theory[bit] += np.abs(amp)**2
    diff = np.abs(emp - prob_theory)
    print(f"Empirical vs theoretical probs = {emp} vs {prob_theory}, Δ={diff}")
    if np.max(diff) < 0.05:
        print("Born rule consistency OK")
    else:
        print("Born rule deviation > 5% (sampling noise or bug)")

    # 3. Expectation vs probability consistency
    p1_theory = (1 - exp_z) / 2
    delta_p = abs(p1_theory - p1_emp)
    print(f"P(1)_emp={p1_emp:.4f}, P(1)_from⟨Z⟩={p1_theory:.4f}, Δ={delta_p:.4e}")
    if delta_p < tol:
        print("⟨Z⟩ vs P(1) self-consistent")
    else:
        print("⟨Z⟩ and P(1) differ more than tolerance")

    print("Validation complete.\n")
