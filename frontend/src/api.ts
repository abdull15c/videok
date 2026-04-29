import type {
  JobCreateResponse,
  JobListResponse,
  JobResponse,
  JobTimelineResponse,
  UploadResponse,
  VideoConfig
} from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8080/api/v1";

export class ApiClient {
  private token: string | null = null;

  setToken(token: string) {
    this.token = token;
  }

  getToken() {
    return this.token;
  }

  private headers(extra?: HeadersInit): HeadersInit {
    return {
      ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
      ...extra
    };
  }

  async auth(username: string, password: string): Promise<string> {
    const res = await fetch(`${API_BASE}/auth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password })
    });
    if (!res.ok) throw new Error(`Auth failed: ${res.status}`);
    const data = (await res.json()) as { access_token: string };
    this.token = data.access_token;
    return data.access_token;
  }

  async upload(file: File): Promise<UploadResponse> {
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API_BASE}/upload`, {
      method: "POST",
      headers: this.headers(),
      body: fd
    });
    if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
    return (await res.json()) as UploadResponse;
  }

  async createJob(inputPath: string, config: Partial<VideoConfig>): Promise<JobCreateResponse> {
    const res = await fetch(`${API_BASE}/jobs`, {
      method: "POST",
      headers: this.headers({ "Content-Type": "application/json" }),
      body: JSON.stringify({ input_path: inputPath, config })
    });
    if (!res.ok) throw new Error(`Create job failed: ${res.status}`);
    return (await res.json()) as JobCreateResponse;
  }

  async listJobs(statusFilter?: string): Promise<JobListResponse> {
    const query = statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : "";
    const res = await fetch(`${API_BASE}/jobs${query}`, {
      headers: this.headers()
    });
    if (!res.ok) throw new Error(`List jobs failed: ${res.status}`);
    return (await res.json()) as JobListResponse;
  }

  async getJob(jobId: string): Promise<JobResponse> {
    const res = await fetch(`${API_BASE}/jobs/${jobId}`, {
      headers: this.headers()
    });
    if (!res.ok) throw new Error(`Get job failed: ${res.status}`);
    return (await res.json()) as JobResponse;
  }

  async getJobTimeline(jobId: string): Promise<JobTimelineResponse> {
    const res = await fetch(`${API_BASE}/jobs/${jobId}/timeline`, {
      headers: this.headers()
    });
    if (!res.ok) throw new Error(`Get job timeline failed: ${res.status}`);
    return (await res.json()) as JobTimelineResponse;
  }
}

export const apiClient = new ApiClient();
