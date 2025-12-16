export async function runPipeline(config, token) {
    const res = await fetch("http://localhost:8000/api/run-pipeline", {
      method: "POST",
      headers: { 
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify(config)
    });
  
    if (!res.ok) {
      const err = await res.text();
      throw new Error(err);
    }
  
    return res.json();
  }
  