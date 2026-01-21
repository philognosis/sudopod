/**
 * Type definitions for Sudopod Synthetic Data Generator
 */

export type PipelineStatus = "pending" | "running" | "completed" | "failed";

export type StageStatus = "pending" | "in_progress" | "completed" | "failed";

export interface PipelineStage {
  id: string;
  name: string;
  description: string;
  status: StageStatus;
  progress: number;
  startedAt?: string;
  completedAt?: string;
  error?: string;
}

export interface TableProgress {
  name: string;
  status: StageStatus;
  rowsGenerated: number;
  totalRows: number;
  progress: number;
}

export interface PipelineJob {
  id: string;
  name: string;
  status: PipelineStatus;
  progress: number;
  currentStage?: string;
  stages: PipelineStage[];
  tables: TableProgress[];
  startedAt: string;
  completedAt?: string;
  error?: string;
}

export interface DataSource {
  id: string;
  name: string;
  type: DataSourceType;
  status: "connected" | "disconnected" | "error";
  tables?: string[];
  createdAt: string;
}

export type DataSourceType =
  | "postgresql"
  | "mysql"
  | "sqlite"
  | "mssql"
  | "csv"
  | "json"
  | "parquet"
  | "pdf"
  | "docx"
  | "audio"
  | "video";

export interface PrivacyProfile {
  epsilon: number;
  delta: number;
  kAnonymity: number;
  lDiversity: number;
  salaryView: "banded" | "dp_protected" | "exact";
  feedbackPersonas: boolean;
}

export interface GenerationConfig {
  sourceId: string;
  tables: string[];
  rowCount: number;
  viewType: "dev_test" | "analytics";
  privacy: PrivacyProfile;
}

export interface GenerationResult {
  jobId: string;
  tablesGenerated: number;
  rowsGenerated: number;
  outputPath: string;
  privacyMetrics: {
    kAnonymity: number;
    lDiversity: number;
    epsilonUsed: number;
  };
}

export interface WebSocketMessage {
  type: "stage_update" | "progress_update" | "job_complete" | "error";
  jobId: string;
  payload: Record<string, unknown>;
}
