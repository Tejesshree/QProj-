# qmlroot/qml/qmlcir/demo_training_ready.py

import numpy as np
from qmlroot.qml.qmlcir.dataset_runner import run_dataset_forward_pass


X = [
    [0.1, 0.4, 0.7],
    [0.2, 0.5, 0.9],
    [0.9, 0.1, 0.3],
    [0.8, 0.3, 0.7],
]
y = [0, 1, 1, 1] 

result = run_dataset_forward_pass(
    X=X,
    y=y,
    fm_type="zz_feature_map",      
    ansatz_type="real_amp_ansatz",      
    n_layers=1,
    ansatz_params=None,           
    visualize_first_sample=True   
)

from qmlroot.qml.qmlcir.text_circuit_drawer import draw_ascii_circuit

# Visualize first circuit from the dataset pass
first_circuit = result.get("first_state_circuit")
if first_circuit is not None:
    print("\n=== ASCII CIRCUIT DIAGRAM ===")
    print(draw_ascii_circuit(first_circuit))


from qmlroot.simulator.validation import validate_physics

# Validate the first sample’s outputs
first_state = result["first_state"]
first_clbits = result["first_clbits"]
if first_state is not None:
    validate_physics(
    first_state,
    first_clbits,
    exp_z=result["preds_expectationZ"][0]
)



print("\n=== BATCH OUTPUTS ===")
print("labels:           ", result["labels"])
print("preds_prob1:      ", [round(p,3) for p in result["preds_prob1"]])
print("preds_expectationZ:", [round(z,3) for z in result["preds_expectationZ"]])
print("learnable params keys:", list(result["ansatz_params_out"].keys())[:6], "...")
