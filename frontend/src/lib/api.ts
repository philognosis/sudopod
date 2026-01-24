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

export interface CreateSourcePayload {
  name: string;
  type: string;
  connection: {
    host?: string;
    port?: number;
    database?: string;
    username?: string;
    password?: string;
    ssl_enabled?: boolean;
    connection_string?: string;
  };
}

export interface TrainAndSeedPayload {
  source_id: string;
  tables?: string[];
  row_multiplier?: number;
  view_type?: string;
}

export interface SourceResponse {
  id: string;
  name: string;
  type: string;
  status: string;
  connection?: {
    host?: string;
    port?: number;
    database?: string;
    username?: string;
    ssl_enabled?: boolean;
  };
  tables?: string[];
  created_at?: string;
  updated_at?: string;
  last_connected_at?: string;
}

export interface TestConnectionResponse {
  success: boolean;
  message?: string;
  error?: string;
  tables?: string[];
}

export interface TrainAndSeedResponse {
  job_id: string;
  status: string;
  message: string;
}

export interface PipelineTableStatus {
  table_name: string;
  status: string;
  rows_processed: number;
  total_rows: number;
  progress_percent: number;
}

export interface PipelineStageStatus {
  stage: string;
  status: string;
  progress_percent: number;
  message: string;
  tables: PipelineTableStatus[];
}

export interface PipelineStatusResponse {
  job_id: string;
  source_id: string;
  source_name: string;
  overall_status: string;
  current_stage: string;
  stages: PipelineStageStatus[];
  total_tables: number;
  tables_with_data: number;
  tables_skipped: number;
  skipped_table_names: string[];
  tables_completed: number;
  total_rows_generated: number;
  output_location?: string;
  output_files?: Record<string, string[]>;
  error_message?: string;
  sudo_won: boolean;
}

export interface JobHistoryItem {
  id: string;
  source_id: string;
  source_name: string;
  status: string;
  rows_generated: number;
  output_location: string | null;
  result: {
    tables_with_data?: number;
    tables_skipped?: number;
    tables_completed?: number;
    total_rows_generated?: number;
    output_files?: Record<string, string[]>;
    sudo_won?: boolean;
  } | null;
  table_statuses: { table_name: string; rows: number }[] | null;
  error_message: string | null;
  created_at: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
  demo_mode: boolean;
  database?: string;
  redis?: string;
}

export const api = {
  // Health check
  async health(): Promise<HealthResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/health`);
    return handleResponse(response);
  },

  // Data Sources
  async listSources(): Promise<SourceResponse[]> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources`);
    return handleResponse(response);
  },

  async getSource(sourceId: string): Promise<SourceResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}`);
    return handleResponse(response);
  },

  async createSource(data: CreateSourcePayload): Promise<SourceResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async deleteSource(sourceId: string): Promise<{ message: string }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}`, {
      method: "DELETE",
    });
    return handleResponse(response);
  },

  async testConnection(sourceId: string): Promise<TestConnectionResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}/test`, {
      method: "POST",
    });
    return handleResponse(response);
  },

  async getTables(sourceId: string): Promise<{ tables: string[] }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}/tables`);
    return handleResponse(response);
  },

  // Generation
  async trainAndSeed(data: TrainAndSeedPayload): Promise<TrainAndSeedResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/generate/train-and-seed`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  // Jobs
  async listJobs(): Promise<unknown[]> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs`);
    return handleResponse(response);
  },

  async getJobStatus(jobId: string): Promise<PipelineStatusResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs/${jobId}/status`);
    return handleResponse(response);
  },

  async cancelJob(jobId: string): Promise<{ message: string }> {
    const response = await fetch(`${API_BASE_URL}/api/v1/jobs/${jobId}/cancel`, {
      method: "POST",
    });
    return handleResponse(response);
  },

  async getSourceJobs(sourceId: string): Promise<JobHistoryItem[]> {
    const response = await fetch(`${API_BASE_URL}/api/v1/sources/${sourceId}/jobs`);
    return handleResponse(response);
  },

  getDownloadUrl(jobId: string, filename: string): string {
    return `${API_BASE_URL}/api/v1/jobs/${jobId}/download/${filename}`;
  },
};

// WebSocket connection for real-time pipeline status updates
export function createStatusWebSocket(
  onMessage: (msg: Record<string, unknown>) => void,
  onError?: (error: Event) => void
): WebSocket {
  const wsUrl = (process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000") + "/api/v1/ws/status";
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
