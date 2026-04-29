interface Props {
  logs: string[];
}

export function LogsPage({ logs }: Props) {
  return (
    <section className="card">
      <h2>Logs</h2>
      <div className="logs">
        {logs.length === 0 ? <p>No logs yet.</p> : logs.map((line, i) => <div key={i}>{line}</div>)}
      </div>
    </section>
  );
}
