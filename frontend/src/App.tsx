import { useState } from "react";
import { apiClient } from "./api";
import { NavBar } from "./components/NavBar";
import { JobsPage } from "./pages/JobsPage";
import { LogsPage } from "./pages/LogsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UploadPage } from "./pages/UploadPage";
import type { VideoConfig } from "./types";

export function App() {
  const [page, setPage] = useState("Upload");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin");
  const [token, setToken] = useState(apiClient.getToken());
  const [jobId, setJobId] = useState("");
  const [logs, setLogs] = useState<string[]>([]);
  const [config, setConfig] = useState<VideoConfig>({
    quality: "max",
    zoom: true,
    ads: true,
    style: "cinematic",
    target_resolution: "1920x1080",
    bitrate: "15M",
    fps: 30
  });

  const pushLog = (line: string) => {
    setLogs((prev) => [`${new Date().toISOString()} ${line}`, ...prev].slice(0, 200));
  };

  const login = async () => {
    try {
      const t = await apiClient.auth(username, password);
      setToken(t);
      pushLog("Auth success");
    } catch (err) {
      pushLog(`Auth failed: ${String(err)}`);
    }
  };

  return (
    <main className="container">
      <h1>Vidom Control Panel</h1>
      <section className="card">
        <h2>Auth</h2>
        <div className="row">
          <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="username" />
          <input value={password} onChange={(e) => setPassword(e.target.value)} placeholder="password" type="password" />
          <button onClick={login}>Get Token</button>
        </div>
        <p className="muted">Token: {token ? `${token.slice(0, 18)}...` : "not set"}</p>
      </section>

      <NavBar page={page} setPage={setPage} />

      {page === "Upload" && <UploadPage onNewJobId={setJobId} pushLog={pushLog} config={config} />}
      {page === "Jobs" && <JobsPage currentJobId={jobId} pushLog={pushLog} />}
      {page === "Settings" && <SettingsPage pushLog={pushLog} config={config} onSave={setConfig} />}
      {page === "Logs" && <LogsPage logs={logs} />}
    </main>
  );
}
