import React, { useState } from "react";
import "../styles/login.css";

// Small inline SVG icons to replace emojis
function AtomIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <g stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="1.5" fill="currentColor" />
        <path d="M2 12c3-6 8-9 10-9s7 3 10 9c-3 6-8 9-10 9S5 18 2 12z" />
        <path d="M6 6c4 2 8 2 12 0" />
      </g>
    </svg>
  );
}

function RobotIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <rect x="3" y="7" width="18" height="11" rx="2" stroke="currentColor" strokeWidth="1.4" fill="none" />
      <rect x="7" y="3" width="10" height="4" rx="1" stroke="currentColor" strokeWidth="1.4" fill="none" />
      <circle cx="9.5" cy="12" r="1" fill="currentColor" />
      <circle cx="14.5" cy="12" r="1" fill="currentColor" />
    </svg>
  );
}

function ChartIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <path d="M3 3v18h18" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <rect x="6" y="10" width="2" height="8" rx="0.4" fill="currentColor" />
      <rect x="10" y="6" width="2" height="12" rx="0.4" fill="currentColor" />
      <rect x="14" y="3" width="2" height="15" rx="0.4" fill="currentColor" />
    </svg>
  );
}

function LockIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <rect x="4" y="10" width="16" height="10" rx="2" stroke="currentColor" strokeWidth="1.4" fill="none" />
      <path d="M8 10V8a4 4 0 0 1 8 0v2" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <circle cx="12" cy="15" r="1" fill="currentColor" />
    </svg>
  );
}

export default function LoginPage({ onLoginSuccess }) {
  const [isLogin, setIsLogin] = useState(true);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const endpoint = isLogin ? "/api/auth/login" : "/api/auth/register";
      const body = isLogin
        ? { username, password }
        : {
            username,
            email,
            password,
          };

      // Register validation
      if (!isLogin) {
        if (password !== passwordConfirm) {
          throw new Error("Passwords do not match");
        }
        if (!email) {
          throw new Error("Email is required");
        }
      }

      const response = await fetch(`http://127.0.0.1:8000${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Authentication failed");
      }

      const data = await response.json();
      // Save token to localStorage
      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("user", JSON.stringify(data.user));

      console.log(`✅ ${isLogin ? "Login" : "Registration"} successful!`);
      onLoginSuccess(data.user, data.access_token);
    } catch (err) {
      console.error(err);
      setError(err.message || "An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      {/* LEFT SIDE - INFO SECTION (70%) */}
      <div className="login-info">
        <div>
          <h1>Quantora</h1>
          <p className="subtitle">Quantum-Aware Machine Learning Simulator</p>

          <div className="login-info-features">
            <div className="feature-item">
              <div className="feature-icon"><AtomIcon size={28} /></div>
              <div>
                <h3>Quantum Computing</h3>
                <p>Design and simulate quantum circuits with advanced quantum gates and operations</p>
              </div>
            </div>

            <div className="feature-item">
              <div className="feature-icon"><RobotIcon size={28} /></div>
              <div>
                <h3>Machine Learning</h3>
                <p>Train variational quantum algorithms with multiple feature maps and ansatz circuits</p>
              </div>
            </div>

            <div className="feature-item">
              <div className="feature-icon"><ChartIcon size={28} /></div>
              <div>
                <h3>Interactive Results</h3>
                <p>Visualize training metrics, loss curves, and quantum circuit statistics in real-time</p>
              </div>
            </div>

            <div className="feature-item">
              <div className="feature-icon"><LockIcon size={28} /></div>
              <div>
                <h3>Secure & Scalable</h3>
                <p>Enterprise-grade authentication with MongoDB persistence for all your experiments</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* RIGHT SIDE - AUTH SECTION (30%) */}
      <div className="login-card">
        <h2>{isLogin ? "Welcome Back" : "Create Account"}</h2>
        <p className="auth-subtitle">
          {isLogin ? "Sign in to your account" : "Join Quantora today"}
        </p>

        {error && <div className="error-message">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              placeholder="Enter username"
            />
          </div>

          {!isLogin && (
            <div className="form-group">
              <label>Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="Enter email"
              />
            </div>
          )}

          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              placeholder="Enter password"
            />
          </div>

          {!isLogin && (
            <div className="form-group">
              <label>Confirm Password</label>
              <input
                type="password"
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                required
                placeholder="Confirm password"
              />
            </div>
          )}

          <button type="submit" disabled={loading}>
            {loading ? (isLogin ? "Signing in..." : "Creating account...") : isLogin ? "Sign In" : "Create Account"}
          </button>
        </form>

        <div className="toggle-auth">
          <p>
            {isLogin ? "Don't have an account?" : "Already have an account?"}{" "}
            <button
              type="button"
              onClick={() => {
                setIsLogin(!isLogin);
                setError(null);
              }}
              className="link-button"
            >
              {isLogin ? "Sign Up" : "Sign In"}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
