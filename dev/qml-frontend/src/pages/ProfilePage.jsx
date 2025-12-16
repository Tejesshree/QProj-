import React, { useState, useEffect, useRef } from "react";
import "../styles/profile.css";
import SavedPipelines from "../components/panels/SavedPipelines";

export default function ProfilePage({ user, token, onBack, onLoadPipeline }) {
  const [editing, setEditing] = useState(false);
  const [showSavedPipelines, setShowSavedPipelines] = useState(false);
  const [stats, setStats] = useState({
    pipeline_runs: 0,
    experiments: 0,
    datasets: 0,
  });
  const [loadingStats, setLoadingStats] = useState(true);
  const [formData, setFormData] = useState({
    username: user?.username || "",
    email: user?.email || "",
    bio: user?.bio || "",
  });
  const [avatarPreview, setAvatarPreview] = useState(user?.avatar_url || null);
  const [avatarFile, setAvatarFile] = useState(null);
  const [avatarRemoved, setAvatarRemoved] = useState(false);
  const fileInputRef = useRef(null);

  // Fetch user statistics on component mount
  useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await fetch("http://localhost:8000/api/auth/stats", {
          method: "GET",
          headers: {
            "Authorization": `Bearer ${token}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setStats(data.stats);
        } else {
          console.error("Failed to fetch statistics");
        }
      } catch (error) {
        console.error("Error fetching statistics:", error);
      } finally {
        setLoadingStats(false);
      }
    };

    if (token) {
      fetchStats();
    }
  }, [token]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSave = () => {
    // TODO: Call API to update user profile
    // send formData and avatarFile to backend (not implemented)
    console.log("Saving profile:", formData, avatarFile);
    setEditing(false);
  };

  const handleAvatarChange = (e) => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    setAvatarFile(f);
    setAvatarPreview(URL.createObjectURL(f));
    setAvatarRemoved(false);
  };

  const handleRemoveAvatar = () => {
    setAvatarFile(null);
    setAvatarPreview(null);
    setAvatarRemoved(true);
    // clear file input value so user can re-upload same file if desired
    if (fileInputRef.current) fileInputRef.current.value = null;
  };

  const getInitials = () => {
    return user?.username
      ?.split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase() || "U";
  };

  return (
    <div className="profile-container">
      {/* HEADER */}
      <div className="profile-header">
        <button className="back-button" onClick={onBack}>
          ← Back to Pipeline
        </button>
        <h1>User Profile</h1>
        <div style={{ width: "100px" }}></div>
      </div>

      {/* PROFILE CONTENT */}
      <div className="profile-content">
        <div className="profile-card profile-main-card">
          {/* PROFILE AVATAR */}
          <div className="profile-avatar-section">
            <div className="profile-avatar">
              {avatarPreview ? (
                <img src={avatarPreview} alt="avatar" className="avatar-image" />
              ) : (
                <div className="avatar-initials">{getInitials()}</div>
              )}

              <button
                className="avatar-edit-btn"
                onClick={() => fileInputRef.current && fileInputRef.current.click()}
                aria-label="Change avatar"
                title="Change avatar"
              >
                ✎
              </button>

              {avatarPreview && (
                <button
                  className="avatar-remove-btn"
                  onClick={handleRemoveAvatar}
                  aria-label="Remove avatar"
                  title="Remove avatar"
                >
                  ✖
                </button>
              )}

              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                style={{ display: "none" }}
                onChange={handleAvatarChange}
              />
            </div>

            <h2 className="profile-username">{user?.username}</h2>
            <p className="member-since">
              Member since {new Date(user?.created_at).toLocaleDateString()}
            </p>
          </div>

          {/* PROFILE DETAILS */}
          <div className="profile-details">
            {!editing ? (
              <>
                <div className="detail-item">
                  <label>Username</label>
                  <p className="muted-text">{formData.username}</p>
                </div>

                <div className="detail-item">
                  <label>Email</label>
                  <p className="muted-text">{formData.email}</p>
                </div>

                {formData.bio && (
                  <div className="detail-item">
                    <label>About</label>
                    <p className="muted-text">{formData.bio}</p>
                  </div>
                )}

                <div className="detail-item">
                  <label>Account Created</label>
                  <p>{new Date(user?.created_at).toLocaleString()}</p>
                </div>

                <button
                  className="edit-button"
                  onClick={() => setEditing(true)}
                >
                  Edit Profile
                </button>
              </>
            ) : (
              <>
                <div className="form-group">
                  <label htmlFor="username">Username</label>
                  <input
                    id="username"
                    type="text"
                    name="username"
                    value={formData.username}
                    onChange={handleChange}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="email">Email</label>
                  <input
                    id="email"
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="bio">About</label>
                  <textarea
                    id="bio"
                    name="bio"
                    rows="3"
                    value={formData.bio}
                    onChange={handleChange}
                    style={{ resize: "vertical" }}
                  />
                </div>

                <div className="button-group">
                  <button
                    className="save-button"
                    onClick={handleSave}
                  >
                    Save Changes
                  </button>
                  <button
                    className="cancel-button"
                    onClick={() => {
                      setEditing(false);
                      setFormData({
                        username: user?.username || "",
                        email: user?.email || "",
                      });
                    }}
                  >
                    Cancel
                  </button>
                </div>
              </>
            )}
          </div>
        </div>

        {/* ACCOUNT STATS */}
        <div className="profile-card">
          <h3>Account Statistics</h3>
          <div className="stats-grid">
            <div className="stat-item">
              <div className="stat-number">{loadingStats ? "..." : stats.pipeline_runs}</div>
              <div className="stat-label">Pipeline Runs</div>
            </div>
            <div className="stat-item">
              <div className="stat-number">{loadingStats ? "..." : stats.experiments}</div>
              <div className="stat-label">Experiments</div>
            </div>
            <div className="stat-item">
              <div className="stat-number">{loadingStats ? "..." : stats.datasets}</div>
              <div className="stat-label">Datasets</div>
            </div>
          </div>
        </div>

        {/* SAVED PIPELINES BUTTON */}
        <div className="profile-card">
          <h3>My Pipelines</h3>
          <button 
            onClick={() => setShowSavedPipelines(true)}
            className="btn-view-pipelines"
          >
            📂 View Saved Pipelines
          </button>
        </div>
      </div>

      {/* SAVED PIPELINES FULL VIEW OVERLAY */}
      {showSavedPipelines && (
        <div className="pipelines-full-view-overlay">
          <div className="pipelines-full-view">
            <SavedPipelines 
              token={token} 
              onLoadPipeline={(pipelineData) => {
                onLoadPipeline(pipelineData);
                setShowSavedPipelines(false);
              }}
              onBackClick={() => setShowSavedPipelines(false)}
            />
          </div>
        </div>
      )}
    </div>
  );
}
