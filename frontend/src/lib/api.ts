/**
 * API client for Sudopod backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.text();
    throw new ApiError(response.status, error || `HTTP ${response.status}`);
  }
  return response.json();
}

export const api = {
  // Health check
  async health(): Promise<{ status: string; version: string }> {
    const response = await fetch(`${API_BASE_URL}/health`);
    return handleResponse(response);
  },

  // Data Sources
  async listSources(): Promise<import("@/types").DataSource[]> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources`);
    return handleResponse(response);
  },

  async createSource(data: {
    name: string;
    type: string;
    connection: Record<string, string>;
  }): Promise<import("@/types").DataSource> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async testConnection(sourceId: string): Promise<{ success: boolean; message: string }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}/test`, {
      method: "POST",
    });
    return handleResponse(response);
  },

  // Jobs
  async listJobs(): Promise<import("@/types").PipelineJob[]> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs`);
    return handleResponse(response);
  },

  async getJob(jobId: string): Promise<import("@/types").PipelineJob> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs/${jobId}`);
    return handleResponse(response);
  },

  async cancelJob(jobId: string): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs/${jobId}/cancel`, {
      method: "POST",
    });
    return handleResponse(response);
  },

  // Generation
  async startGeneration(
    config: import("@/types").GenerationConfig
  ): Promise<{ jobId: string }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    });
    return handleResponse(response);
  },
};

// WebSocket connection for real-time updates
export function createWebSocket(
  jobId: string,
  onMessage: (msg: import("@/types").WebSocketMessage) => void,
  onError?: (error: Event) => void
): WebSocket {
  const wsUrl = (process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000") + `/ws/jobs/${jobId}`;
  const ws = new WebSocket(wsUrl);

  ws.onmessage = (event) => {
    try {
      const message = JSON.parse(event.data);
      onMessage(message);
    } catch (e) {
      console.error("Failed to parse WebSocket message:", e);
    }
  };

  ws.onerror = (error) => {
    console.error("WebSocket error:", error);
    onError?.(error);
  };

  return ws;
}
