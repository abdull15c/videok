import { useState } from "react";
import type { VideoConfig } from "../types";

interface Props {
  pushLog: (line: string) => void;
  config: VideoConfig;
  onSave: (config: VideoConfig) => void;
}

export function SettingsPage({ pushLog, config, onSave }: Props) {
  const [zoom, setZoom] = useState(config.zoom);
  const [ads, setAds] = useState(config.ads);
  const [style, setStyle] = useState(config.style);

  const save = () => {
    const updated: VideoConfig = { ...config, zoom, ads, style };
    onSave(updated);
    pushLog(`Settings updated: zoom=${zoom}, ads=${ads}, style=${style}`);
  };

  return (
    <section className="card">
      <h2>Settings</h2>
      <label>
        <input type="checkbox" checked={zoom} onChange={(e) => setZoom(e.target.checked)} />
        Enable Smart Zoom
      </label>
      <label>
        <input type="checkbox" checked={ads} onChange={(e) => setAds(e.target.checked)} />
        Enable Ads
      </label>
      <label>
        Style:
        <select value={style} onChange={(e) => setStyle(e.target.value)}>
          <option value="cinematic">cinematic</option>
          <option value="vlog">vlog</option>
          <option value="iphone">iphone</option>
        </select>
      </label>
      <button onClick={save}>
        Save
      </button>
    </section>
  );
}
