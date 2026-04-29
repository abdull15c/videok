import { useState } from "react";
import { apiClient } from "../api";
import type { VideoConfig } from "../types";

interface Props {
  onNewJobId: (id: string) => void;
  pushLog: (line: string) => void;
  config: VideoConfig;
}

export function UploadPage({ onNewJobId, pushLog, config }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async () => {
    if (!file) return;
    setBusy(true);
    try {
      const uploaded = await apiClient.upload(file);
      pushLog(`Uploaded: ${uploaded.input_path}`);
      const job = await apiClient.createJob(uploaded.input_path, config);
      pushLog(`Job created: ${job.job_id}`);
      onNewJobId(job.job_id);
    } catch (err) {
      pushLog(`Upload/create failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card">
      <h2>Upload Video</h2>
      <input type="file" accept="video/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      <button disabled={!file || busy} onClick={onSubmit}>
        {busy ? "Processing..." : "Upload and Create Job"}
      </button>
    </section>
  );
}
