import numpy as np
from .spsa_optimizer import spsa_step

def spsa_update(params, cost_fn, lr, eps):
    return spsa_step(params, cost_fn, alpha=lr, epsilon=eps)

def gd_update(params, grad):
    return params - 0.1 * grad

def adam_update(params, grad, m, v, t, lr=0.1, beta1=0.9, beta2=0.999):
    m = beta1*m + (1-beta1)*grad
    v = beta2*v + (1-beta2)*(grad**2)
    m_hat = m/(1-beta1**t)
    v_hat = v/(1-beta2**t)
    step = lr * m_hat / (np.sqrt(v_hat) + 1e-8)
    return params - step, m, v
