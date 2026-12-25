import { useState } from "react";
import { api } from "../api.js";

const LINK_ONLY = ["naukri", "indeed", "foundit", "instahyre", "cutshort"];

export default function SourcesCard({ sources, run, onChange }) {
  const [url, setUrl] = useState("");
  const [name, setName] = useState("");

  async function add(e) {
    e.preventDefault();
    if (!url.trim()) return;
    const result = await run(() => api.addSource(url.trim(), name.trim()), "Link added.");
    if (result) {
      onChange(result);
      setUrl("");
      setName("");
    }
  }

  async function toggle(source) {
    const result = await run(() => api.toggleSource(source.id, !source.enabled));
    if (result) onChange(result);
  }

  async function remove(source) {
    if (!window.confirm(`Remove ${source.name}?`)) return;
    const result = await run(() => api.deleteSource(source.id), "Link removed.");
    if (result) onChange(result);
  }

  return (
    <section className="card">
      <div className="card-head">
        <h2>3. Job portals</h2>
      </div>

      <ul className="sources">
        {sources.map((source) => (
          <li key={source.id}>
            <label className="checkbox">
              <input type="checkbox" checked={source.enabled} onChange={() => toggle(source)} />
              <span>
                {source.name}
                {LINK_ONLY.includes(source.type) && <span className="pill">link</span>}
              </span>
            </label>
            {source.custom && (
              <button className="btn icon" onClick={() => remove(source)} title="Remove">
                ×
              </button>
            )}
          </li>
        ))}
      </ul>

      <p className="muted small">
        Portals marked <span className="pill">link</span> block automatic reading. You get ready-made
        search links for them instead.
      </p>

      <form onSubmit={add} className="add-source">
        <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Paste a job page link" />
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name (optional)" />
        <button className="btn full" type="submit">
          Add link
        </button>
      </form>
      <p className="muted small">
        Works with LinkedIn or Hirist search links, company job boards (Greenhouse, Lever, Ashby), RSS feeds and
        most career pages.
      </p>
    </section>
  );
}
