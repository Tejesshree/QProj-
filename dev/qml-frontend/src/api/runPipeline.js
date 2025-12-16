import axios from "axios";

export async function runPipeline(payload) {
  try {
    const response = await axios.post(
      "http://127.0.0.1:8000/api/run-pipeline",
      payload,
      {
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    return { success: true, data: response.data };
  } catch (error) {
    console.error("Pipeline error:", error);
    return { success: false, error };
  }
}
