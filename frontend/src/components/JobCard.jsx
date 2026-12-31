function postedLabel(iso) {
  if (!iso) return "Date unknown";
  const hours = (Date.now() - new Date(iso).getTime()) / 36e5;
  if (hours < 24) return "Today";
  const days = Math.floor(hours / 24);
  return days === 1 ? "1 day ago" : `${days} days ago`;
}

function scoreClass(score) {
  if (score >= 70) return "score high";
  if (score >= 50) return "score mid";
  return "score low";
}

export default function JobCard({ job, onHide, onApplied, onHideCompany, onReferral, onResume }) {
  return (
    <article className="job">
      <div className={scoreClass(job.score)} title="How well this job matches your resume">
        {job.score}%
      </div>

      <div className="job-body">
        <a className="job-title" href={job.url} target="_blank" rel="noreferrer">
          {job.title}
        </a>
        <div className="job-meta">
          <b>{job.company}</b>
          {job.location && <span>📍 {job.location}</span>}
          <span>🕒 {postedLabel(job.posted_at)}</span>
          {job.experience && <span>💼 {job.experience}</span>}
          <span className="source">{job.source}</span>
        </div>
        {job.matched_skills?.length > 0 && (
          <div className="skills">
            {job.matched_skills.map((s) => (
              <span key={s} className="tag small">
                {s}
              </span>
            ))}
          </div>
        )}
        {job.snippet && <p className="snippet">{job.snippet}</p>}
      </div>

      <div className="job-actions">
        <a className="btn primary" href={job.url} target="_blank" rel="noreferrer">
          Apply ↗
        </a>
        <button className="btn" onClick={() => onResume(job)} title="Make a resume for this job with CVMaker">
          ⬇ Download resume
        </button>
        <button className="btn referral" onClick={() => onReferral(job)}>
          ✉ Referral
        </button>
        <button className="btn" onClick={() => onApplied(job)}>
          ✓ Applied
        </button>
        <button className="btn" onClick={() => onHide(job)}>
          Hide
        </button>
        <button className="btn link small" onClick={() => onHideCompany(job.company)}>
          Hide company
        </button>
      </div>
    </article>
  );
}
