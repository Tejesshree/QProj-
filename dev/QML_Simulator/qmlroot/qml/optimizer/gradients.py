# qmlroot/qml/optimizer/gradients.py

import copy
import numpy as np


def finite_diff_grad_params(cost_fn, params, eps=1e-2):
    """
    Compute numerical gradients dC/dtheta for a dict of parameters using
    symmetric finite differences:

        dC/dθ ≈ [C(θ + eps) - C(θ - eps)] / (2 * eps)

    Args:
        cost_fn:  function(params_dict) -> scalar loss
        params:   dict of {param_name: value}
        eps:      small perturbation step

    Returns:
        grads: dict {param_name: dC/d(param_name)}
    """
    grads = {}
    # Make sure we work on a stable list of keys
    param_keys = list(params.keys())

    base_params = params  # assume caller passes a dict

    for k in param_keys:
        # copy base params for +eps and -eps
        params_plus = copy.deepcopy(base_params)
        params_minus = copy.deepcopy(base_params)

        params_plus[k] = params_plus[k] + eps
        params_minus[k] = params_minus[k] - eps

        # evaluate cost
        c_plus = cost_fn(params_plus)
        c_minus = cost_fn(params_minus)

        grads[k] = (c_plus - c_minus) / (2.0 * eps)

    return grads
