import { useState, useEffect } from "react";
import PipelineBuilder from "./pages/PipelineBuilder";
import LoginPage from "./pages/LoginPage";
import ProfilePage from "./pages/ProfilePage";

export default function App() {
  const [token, setToken] = useState(null);
  const [user, setUser] = useState(null);
  const [currentPage, setCurrentPage] = useState("pipeline"); // "pipeline" or "profile"
  const [loadPipelineCallback, setLoadPipelineCallback] = useState(null);
  
  // Preserve pipeline state when navigating between pages
  const [pipelineState, setPipelineState] = useState({
    nodes: [],
    edges: [],
    selectedNode: null,
    pipelineResult: null,
    isViewMode: false,
    loadedPipelineId: null,
  });

  // Preserve the original working pipeline state (before loading a saved pipeline)
  const [originalWorkingPipeline, setOriginalWorkingPipeline] = useState({
    nodes: [],
    edges: [],
    selectedNode: null,
    pipelineResult: null,
  });

  useEffect(() => {
    const storedToken = localStorage.getItem("access_token");
    const storedUser = localStorage.getItem("user");
    if (storedToken && storedUser) {
      setToken(storedToken);
      setUser(JSON.parse(storedUser));
    }
  }, []);

  // Listen for hash changes to handle profile page navigation
  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash;
      if (hash === "#/profile") {
        setCurrentPage("profile");
      } else {
        setCurrentPage("pipeline");
      }
    };

    window.addEventListener("hashchange", handleHashChange);
    handleHashChange(); // Check initial hash

    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  const handleLoginSuccess = (userData, authToken) => {
    setToken(authToken);
    setUser(userData);
    localStorage.setItem("access_token", authToken);
    localStorage.setItem("user", JSON.stringify(userData));
    setCurrentPage("pipeline");
    window.location.hash = "#/";
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    setCurrentPage("pipeline");
    window.location.hash = "#/";
  };

  const handleBackToProfile = () => {
    setCurrentPage("pipeline");
    window.location.hash = "#/";
  };

  // Handle loading a pipeline from ProfilePage
  const handleLoadPipelineFromProfile = (pipelineData) => {
    // Save current working pipeline before loading saved pipeline
    console.log(" Saving working pipeline state before loading saved pipeline:", pipelineState);
    setOriginalWorkingPipeline({
      nodes: pipelineState.nodes,
      edges: pipelineState.edges,
      selectedNode: pipelineState.selectedNode,
      pipelineResult: pipelineState.pipelineResult,
    });

    // Now load the saved pipeline
    if (setPipelineState) {
      setPipelineState({
        nodes: pipelineData.nodes || [],
        edges: pipelineData.edges || [],
        selectedNode: null,
        pipelineResult: pipelineData.result || null,
        isViewMode: true,
        loadedPipelineId: pipelineData.pipelineId,
      });
    }
    // Navigate back to pipeline
    setCurrentPage("pipeline");
    window.location.hash = "#/";
  };

  // Restore working pipeline when going back from saved pipeline view
  const handleRestoreWorkingPipeline = () => {
    console.log(" Restoring working pipeline:", originalWorkingPipeline);
    setPipelineState({
      nodes: originalWorkingPipeline.nodes,
      edges: originalWorkingPipeline.edges,
      selectedNode: originalWorkingPipeline.selectedNode,
      pipelineResult: originalWorkingPipeline.pipelineResult,
      isViewMode: false,
      loadedPipelineId: null,
    });
  };

  if (!token || !user) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />;
  }

  if (currentPage === "profile") {
    return <ProfilePage user={user} token={token} onBack={handleBackToProfile} onLoadPipeline={handleLoadPipelineFromProfile} />;
  }

  return (
    <PipelineBuilder 
      token={token} 
      user={user} 
      onLogout={handleLogout} 
      onRegisterLoadPipeline={setLoadPipelineCallback}
      pipelineState={pipelineState}
      setPipelineState={setPipelineState}
      onRestoreWorkingPipeline={handleRestoreWorkingPipeline}
    />
  );
}
