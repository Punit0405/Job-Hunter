import { api } from "../api.js";

function JobRow({ job, actionLabel, onAction }) {
  return (
    <li className="saved-row">
      <div>
        <a href={job.url} target="_blank" rel="noreferrer">
          {job.title}
        </a>
        <span className="muted"> · {job.company}</span>
        {job.at && <span className="muted small"> · {new Date(job.at).toLocaleDateString()}</span>}
      </div>
      <button className="btn small" onClick={onAction}>
        {actionLabel}
      </button>
    </li>
  );
}

export default function SavedLists({ tab, state, run, update }) {
  async function unmarkApplied(key) {
    const list = await run(() => api.unmarkApplied(key), "Removed from Applied. It can show up in the next search.");
    if (list) update({ applied: list });
  }

  async function unhideJob(key) {
    const list = await run(() => api.unhideJob(key), "Unhidden. It can show up in the next search.");
    if (list) update({ blacklist_jobs: list });
  }

  async function unhideCompany(name) {
    const list = await run(() => api.unhideCompany(name), `${name} unhidden.`);
    if (list) update({ blacklist_companies: list });
  }

  if (tab === "applied") {
    const applied = [...state.applied].sort((a, b) => (b.at || "").localeCompare(a.at || ""));
    return (
      <div className="card">
        <h2>Jobs you applied to</h2>
        {applied.length === 0 && <p className="muted">Nothing yet. Click “✓ Applied” on a job after you apply.</p>}
        <ul className="saved">
          {applied.map((job) => (
            <JobRow key={job.key} job={job} actionLabel="Undo" onAction={() => unmarkApplied(job.key)} />
          ))}
        </ul>
      </div>
    );
  }

  const hidden = [...state.blacklist_jobs].sort((a, b) => (b.at || "").localeCompare(a.at || ""));
  return (
    <>
      <div className="card">
        <h2>Hidden companies</h2>
        {state.blacklist_companies.length === 0 && <p className="muted">No hidden companies.</p>}
        <div className="skills">
          {state.blacklist_companies.map((name) => (
            <span className="tag" key={name}>
              {name}
              <button onClick={() => unhideCompany(name)} title="Unhide">
                ×
              </button>
            </span>
          ))}
        </div>
      </div>
      <div className="card">
        <h2>Hidden jobs</h2>
        {hidden.length === 0 && <p className="muted">No hidden jobs.</p>}
        <ul className="saved">
          {hidden.map((job) => (
            <JobRow key={job.key} job={job} actionLabel="Unhide" onAction={() => unhideJob(job.key)} />
          ))}
        </ul>
      </div>
    </>
  );
}
