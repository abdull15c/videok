import { useEffect, useState } from "react";
import { apiClient } from "../api";
import type { JobResponse, JobTimelineResponse } from "../types";

interface Props {
  currentJobId: string;
  pushLog: (line: string) => void;
}

export function JobsPage({ currentJobId, pushLog }: Props) {
  const [jobId, setJobId] = useState(currentJobId);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [items, setItems] = useState<JobResponse[]>([]);
  const [timeline, setTimeline] = useState<JobTimelineResponse | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [progressHistory, setProgressHistory] = useState<number[]>([]);

  const phaseOrder = ["validate", "proxy", "analyze", "planning", "render", "finalize", "done"];
  const currentPhase = timeline?.current_phase ?? "";
  const currentIndex = phaseOrder.indexOf(currentPhase);

  const fetchJob = async () => {
    if (!jobId) return;
    try {
      const data = await apiClient.getJob(jobId);
      setJob(data);
      pushLog(`Job ${jobId}: ${data.status}`);
      const timelineData = await apiClient.getJobTimeline(jobId);
      setTimeline(timelineData);
      const percent = Number((timelineData.progress as { percent?: number }).percent ?? 0);
      setProgressHistory((prev) => [...prev.slice(-39), percent]);
    } catch (err) {
      pushLog(`Get job failed: ${String(err)}`);
    }
  };

  const fetchList = async () => {
    try {
      const data = await apiClient.listJobs();
      setItems(data.items);
      pushLog(`Loaded jobs list: ${data.items.length}`);
    } catch (err) {
      pushLog(`List jobs failed: ${String(err)}`);
    }
  };

  useEffect(() => {
    if (!autoRefresh || !jobId) return;
    const timer = setInterval(() => {
      fetchJob().catch(() => undefined);
    }, 3000);
    return () => clearInterval(timer);
  }, [autoRefresh, jobId]);

  const progressPercent = Number((timeline?.progress as { percent?: number })?.percent ?? 0);
  const phaseStartedAt = job?.phase_started_at ? new Date(job.phase_started_at).getTime() : 0;
  const elapsedSec = phaseStartedAt > 0 ? Math.max(0, (Date.now() - phaseStartedAt) / 1000) : 0;
  const etaSec =
    progressPercent > 0 && progressPercent < 100
      ? Math.max(0, (elapsedSec / progressPercent) * (100 - progressPercent))
      : 0;

  const sparklinePoints = progressHistory
    .map((v, i) => {
      const x = (i / Math.max(progressHistory.length - 1, 1)) * 160;
      const y = 32 - (Math.max(0, Math.min(100, v)) / 100) * 28;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <section className="card">
      <h2>Jobs List</h2>
      <div className="row">
        <input value={jobId} onChange={(e) => setJobId(e.target.value)} placeholder="Job ID" />
        <button onClick={fetchJob}>Refresh Status</button>
        <button onClick={fetchList}>Refresh List</button>
        <label className="muted">
          <input
            type="checkbox"
            checked={autoRefresh}
            onChange={(e) => setAutoRefresh(e.target.checked)}
          />
          auto-refresh
        </label>
      </div>
      {items.length > 0 && (
        <pre className="json">
          {JSON.stringify(
            items.map((x) => ({ id: x.id, status: x.status, created_at: x.created_at })),
            null,
            2
          )}
        </pre>
      )}
      {timeline && (
        <div className="card phase-card">
          <h3>Runtime Progress</h3>
          <div className="phase-bar">
            {phaseOrder.map((phase, idx) => {
              const state =
                idx < currentIndex ? "done" : idx === currentIndex ? "current" : "pending";
              return (
                <div key={phase} className={`phase-node ${state}`}>
                  <span className="phase-label">{phase}</span>
                </div>
              );
            })}
          </div>
          <div className="phase-grid">
            <div>phase: <b>{timeline.current_phase}</b></div>
            <div>attempt: <b>{timeline.attempt}</b></div>
            <div>
              percent: <b>{String(progressPercent)}%</b>
            </div>
            <div>elapsed: <b>{Math.round(elapsedSec)}s</b></div>
            <div>ETA: <b>{Math.round(etaSec)}s</b></div>
          </div>
          <div className="sparkline-wrap">
            <svg width="170" height="36" viewBox="0 0 170 36" className="sparkline">
              <rect x="0" y="0" width="170" height="36" rx="6" ry="6" className="spark-bg" />
              {sparklinePoints && <polyline points={sparklinePoints} className="spark-line" />}
            </svg>
          </div>
          <pre className="json">
            {JSON.stringify(
              {
                progress: timeline.progress,
                clips: (timeline.timeline?.clips as unknown[] | undefined)?.length ?? 0
              },
              null,
              2
            )}
          </pre>
        </div>
      )}
      {job && (
        <pre className="json">{JSON.stringify(job, null, 2)}</pre>
      )}
    </section>
  );
}
