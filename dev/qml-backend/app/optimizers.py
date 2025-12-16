"""
Optimizer implementations for variational quantum algorithms.
Supports: SPSA, Finite Difference, Adam, RMSProp
"""
import numpy as np


class AdamOptimizer:
    """Adam optimizer with bias correction."""
    
    def __init__(self, lr=0.01, beta1=0.9, beta2=0.999, eps=1e-8):
        """
        Initialize Adam optimizer.
        
        Args:
            lr: Learning rate
            beta1: Exponential decay rate for 1st moment estimates (default: 0.9)
            beta2: Exponential decay rate for 2nd moment estimates (default: 0.999)
            eps: Small constant for numerical stability (default: 1e-8)
        """
        self.lr = lr
        self.beta1 = beta1
        self.beta2 = beta2
        self.eps = eps
        self.m = None  # 1st moment (mean of gradients)
        self.v = None  # 2nd moment (mean of squared gradients)
        self.t = 0    # timestep
    
    def step(self, params, grads):
        """
        Perform one optimization step.
        
        Args:
            params: Current parameters
            grads: Gradients w.r.t. parameters
            
        Returns:
            Updated parameters
        """
        if self.m is None:
            self.m = np.zeros_like(grads)
            self.v = np.zeros_like(grads)
        
        self.t += 1
        
        # Update biased first moment estimate
        self.m = self.beta1 * self.m + (1 - self.beta1) * grads
        
        # Update biased second raw moment estimate
        self.v = self.beta2 * self.v + (1 - self.beta2) * (grads ** 2)
        
        # Bias-corrected first moment estimate
        m_hat = self.m / (1 - self.beta1 ** self.t)
        
        # Bias-corrected second raw moment estimate
        v_hat = self.v / (1 - self.beta2 ** self.t)
        
        # Update parameters
        return params - self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


class RMSPropOptimizer:
    """RMSProp (Root Mean Square Propagation) optimizer."""
    
    def __init__(self, lr=0.01, beta=0.9, eps=1e-8):
        """
        Initialize RMSProp optimizer.
        
        Args:
            lr: Learning rate
            beta: Decay rate for squared gradients (default: 0.9)
            eps: Small constant for numerical stability (default: 1e-8)
        """
        self.lr = lr
        self.beta = beta
        self.eps = eps
        self.v = None  # Mean squared gradients
    
    def step(self, params, grads):
        """
        Perform one optimization step.
        
        Args:
            params: Current parameters
            grads: Gradients w.r.t. parameters
            
        Returns:
            Updated parameters
        """
        if self.v is None:
            self.v = np.zeros_like(grads)
        
        # Update mean squared gradients
        self.v = self.beta * self.v + (1 - self.beta) * (grads ** 2)
        
        # Update parameters
        return params - self.lr * grads / (np.sqrt(self.v) + self.eps)


class SPSAOptimizer:
    """Simultaneous Perturbation Stochastic Approximation optimizer."""
    
    def __init__(self, lr=0.01, eps=0.05):
        """
        Initialize SPSA optimizer.
        
        Args:
            lr: Learning rate (alpha)
            eps: Perturbation magnitude (c)
        """
        self.lr = lr
        self.eps = eps
    
    def step(self, params, grads):
        """
        Perform one SPSA optimization step.
        
        Args:
            params: Current parameters
            grads: Gradients (or estimated gradients via SPSA)
            
        Returns:
            Updated parameters
        """
        # Standard gradient descent step with SPSA-style update
        return params - self.lr * grads


class FiniteDifferenceOptimizer:
    """Finite difference gradient estimation optimizer."""
    
    def __init__(self, lr=0.01, eps=0.05):
        """
        Initialize Finite Difference optimizer.
        
        Args:
            lr: Learning rate
            eps: Finite difference step size
        """
        self.lr = lr
        self.eps = eps
    
    def step(self, params, grads):
        """
        Perform one finite difference optimization step.
        
        Args:
            params: Current parameters
            grads: Gradients (estimated via finite differences)
            
        Returns:
            Updated parameters
        """
        # Standard gradient descent step
        return params - self.lr * grads
