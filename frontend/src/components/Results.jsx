import { useMemo, useState } from "react";
import JobCard from "./JobCard.jsx";

export default function Results({ results, hasProfile, searching, onHide, onApplied, onHideCompany, onReferral, onResume }) {
  const [filter, setFilter] = useState("");
  const [source, setSource] = useState("all");
  const [sort, setSort] = useState("score");
  const [showStatus, setShowStatus] = useState(false);

  const jobs = results?.jobs || [];
  const sourceNames = [...new Set(jobs.map((j) => j.source))].sort();

  const visibleJobs = useMemo(() => {
    const text = filter.trim().toLowerCase();
    const list = jobs.filter((job) => {
      if (source !== "all" && job.source !== source) return false;
      if (!text) return true;
      return `${job.title} ${job.company} ${job.location}`.toLowerCase().includes(text);
    });
    if (sort === "date") {
      return [...list].sort((a, b) => (b.posted_at || "").localeCompare(a.posted_at || ""));
    }
    return list;
  }, [jobs, filter, source, sort]);

  if (searching) {
    return (
      <div className="empty">
        <div className="spinner" />
        <h3>Searching job portals…</h3>
        <p className="muted">This usually takes 30 to 60 seconds. LinkedIn is the slowest.</p>
      </div>
    );
  }

  if (!hasProfile) {
    return (
      <div className="empty">
        <h3>Start by uploading your resume</h3>
        <p className="muted">We read your skills and job titles, then search the portals you pick.</p>
      </div>
    );
  }

  if (!results?.searched_at) {
    return (
      <div className="empty">
        <h3>Ready when you are</h3>
        <p className="muted">Check your keywords and settings, then click “Search jobs”.</p>
      </div>
    );
  }

  const statuses = results.statuses || [];
  const failed = statuses.filter((s) => !s.ok);

  return (
    <div>
      <div className="summary">
        <span>
          Last search: <b>{new Date(results.searched_at).toLocaleString()}</b> · scanned{" "}
          {results.total_scanned ?? "?"} jobs · {jobs.length} match your resume
        </span>
        <button className="btn link small" onClick={() => setShowStatus(!showStatus)}>
          {showStatus ? "Hide" : "Show"} portal details {failed.length > 0 && `(${failed.length} had problems)`}
        </button>
      </div>

      {showStatus && (
        <div className="status-grid">
          {statuses.map((s) => (
            <div key={s.source} className={s.ok ? "status ok" : "status fail"} title={s.message}>
              <b>{s.source}</b>
              <span>{s.ok ? `${s.found} found · ${s.seconds}s` : s.message}</span>
            </div>
          ))}
        </div>
      )}

      {results.quick_links?.length > 0 && (
        <details className="quick-links">
          <summary>Open searches on portals that block scripts ({results.quick_links.length} links)</summary>
          <div className="quick-grid">
            {results.quick_links.map((link) => (
              <a key={link.url} href={link.url} target="_blank" rel="noreferrer" className="quick">
                <b>{link.source}</b> {link.keyword}
                {link.location && ` · ${link.location}`} ↗
              </a>
            ))}
          </div>
        </details>
      )}

      <div className="filters">
        <input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="Filter by title, company, city…" />
        <select value={source} onChange={(e) => setSource(e.target.value)}>
          <option value="all">All portals</option>
          {sourceNames.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="score">Best match first</option>
          <option value="date">Newest first</option>
        </select>
      </div>

      {visibleJobs.length === 0 && (
        <div className="empty small">
          <p className="muted">
            No jobs here. Try more days, a lower minimum score, or different keywords.
          </p>
        </div>
      )}

      <div className="job-list">
        {visibleJobs.map((job) => (
          <JobCard
            key={job.key}
            job={job}
            onHide={onHide}
            onApplied={onApplied}
            onHideCompany={onHideCompany}
            onReferral={onReferral}
            onResume={onResume}
          />
        ))}
      </div>
    </div>
  );
}
