export type JobStatus = "pending" | "running" | "retrying" | "done" | "failed";

export interface UploadResponse {
  filename: string;
  input_path: string;
}

export interface JobCreateResponse {
  job_id: string;
  status: JobStatus;
}

export interface VideoConfig {
  quality: string;
  zoom: boolean;
  ads: boolean;
  style: string;
  target_resolution: string;
  bitrate: string;
  fps: number;
}

export interface JobResponse {
  id: string;
  input_path: string;
  output_path: string | null;
  status: JobStatus;
  current_phase: string;
  attempt: number;
  phase_started_at: string | null;
  phase_finished_at: string | null;
  error: string | null;
  config: Record<string, unknown>;
  context: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface JobListResponse {
  items: JobResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface JobTimelineResponse {
  job_id: string;
  current_phase: string;
  attempt: number;
  progress: Record<string, unknown>;
  timeline: Record<string, unknown>;
}
