# qmlroot/qml/optimizer/spsa_optimizer.py

import numpy as np

def spsa_step(params, cost_fn, alpha=0.1, epsilon=0.05, return_grad=False):
    theta = np.array(list(params.values()))
    keys = list(params.keys())

    # random ±1 vector
    delta = np.random.choice([-1, 1], size=len(theta))

    # two perturbed params
    plus_params = dict(zip(keys, theta + epsilon * delta))
    minus_params = dict(zip(keys, theta - epsilon * delta))

    loss_plus = cost_fn(plus_params)
    loss_minus = cost_fn(minus_params)

    # stochastic gradient estimate
    grad_est = dict(zip(keys, (loss_plus - loss_minus) / (2 * epsilon * delta)))

    # update parameters
    new_theta = theta - alpha * np.array(list(grad_est.values()))
    new_params = dict(zip(keys, new_theta))

    if return_grad:
        return new_params, loss_plus, loss_minus, grad_est
    return new_params, loss_plus, loss_minus
