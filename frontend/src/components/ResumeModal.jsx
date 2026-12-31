import { useEffect, useRef, useState } from "react";
import { api, saveFile } from "../api.js";

const CONFIRMED_REASON = "You confirmed this";
const LEVELS = ["required", "general", "preferred"];
const LEVEL_PILLS = { required: "pill", general: "pill gray", preferred: "pill green" };
const SOURCES = {
  saved: "the saved job description",
  page: "the job page",
  pasted: "the description you pasted",
};

function KeywordList({ items, isTicked, onToggle, disabled }) {
  return (
    <ul className="keyword-list">
      {items.map((item) => (
        <li key={item.name}>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={isTicked(item.name)}
              onChange={(e) => onToggle(item.name, e.target.checked)}
              disabled={disabled}
            />
            {item.name}
            {item.reason ? (
              <span className="muted small">{item.reason}</span>
            ) : (
              <span className={LEVEL_PILLS[item.level] || "pill gray"}>{item.level}</span>
            )}
          </label>
        </li>
      ))}
    </ul>
  );
}

export default function ResumeModal({ job, onClose }) {
  const [result, setResult] = useState(null);
  const [draft, setDraft] = useState("");
  const [pasted, setPasted] = useState("");
  // Only what the user clicked. Anything else keeps its group's default.
  const [choices, setChoices] = useState({});
  const [working, setWorking] = useState("check"); // "", "check", "ai", "edit" or "download"
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const latest = useRef(0);

  useEffect(() => {
    check();
    return () => {
      latest.current += 1; // Ignore answers that arrive after closing.
    };
  }, [job.key]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function start(kind, action, onSuccess) {
    const id = ++latest.current;
    setWorking(kind);
    setError("");
    setDone("");
    try {
      const data = await action();
      if (id !== latest.current) return;
      onSuccess(data);
    } catch (e) {
      if (id !== latest.current) return;
      setError(e.message);
    }
    setWorking("");
  }

  function check({ text = pasted, ai = false, fresh = false } = {}) {
    const query = { key: job.key };
    if (fresh) query.fresh = true;
    if (text) query.text = text;
    if (ai) query.ai = true;
    return start(ai ? "ai" : "check", () => api.checkResume(query), (data) => {
      setPasted(text);
      setResult(data);
    });
  }

  const saved = result?.saved;
  const ready = result && !result.need_description && !saved;
  const matched = ready ? result.keywords.matched : [];
  const added = ready ? result.keywords.added : [];
  const gaps = ready
    ? [...result.keywords.gaps].sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level))
    : [];

  const addedTicked = (name) => choices[name] ?? true;
  const gapTicked = (name) => choices[name] ?? false;

  function toggle(name, ticked) {
    setChoices((old) => ({ ...old, [name]: ticked }));
    setDone("");
  }

  function selection() {
    const query = {
      key: job.key,
      extra: result.extra,
      confirmed: [
        ...added.filter((k) => k.reason === CONFIRMED_REASON && addedTicked(k.name)),
        ...gaps.filter((k) => gapTicked(k.name)),
      ].map((k) => k.name),
      skip: added.filter((k) => !addedTicked(k.name)).map((k) => k.name),
    };
    if (pasted) query.text = pasted;
    return query;
  }

  function download(action) {
    return start("download", action, (file) => {
      saveFile(file);
      setDone(`Downloaded ${file.filename}. Read it once before you apply.`);
    });
  }

  function edit() {
    // Browsers only allow a new tab during the click, so open it now and fill it when the link arrives.
    const tab = window.open("", "_blank");
    const query = selection();
    return start(
      "edit",
      async () => {
        try {
          const { url } = await api.editResume(query);
          if (tab) {
            tab.opener = null;
            tab.location.href = url;
          }
          return await api.checkResume({ key: job.key });
        } catch (e) {
          tab?.close();
          throw e;
        }
      },
      setResult
    );
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal narrow" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <div>
            <h2>Resume for this job</h2>
            <p className="muted small">
              {job.title} · <b>{job.company}</b>
            </p>
          </div>
          <button className="btn icon" onClick={onClose} title="Close">
            ×
          </button>
        </div>

        <div className="modal-body">
          {!result && working && (
            <div>
              <div className="spinner small" />
              <p className="muted small">Comparing the job description with your resume…</p>
            </div>
          )}

          {result?.need_description && (
            <section>
              <p>{result.message}</p>
              <p>
                <a href={job.url} target="_blank" rel="noreferrer">
                  Open the job page ↗
                </a>
              </p>
              <label htmlFor="job-description">Job description</label>
              <textarea
                id="job-description"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                rows={10}
                placeholder="Paste the full job description here"
                disabled={!!working}
              />
            </section>
          )}

          {saved && (
            <section>
              <p>
                You have a resume for this job in CVMaker: <b>{saved.name}</b>
              </p>
              <p className="muted small">
                Edit the keywords and text there. It saves by itself. Then download it there or here; both give your
                edited version. CVMaker score when this window opened: {saved.score} out of 100.
              </p>
            </section>
          )}

          {ready && (
            <>
              <section>
                <div className="match-change">
                  <span>Match with this job:</span>
                  <b>
                    {result.score.before} → {result.score.after} out of 100
                  </b>
                </div>
                <p className="muted small">
                  CVMaker profile: <b>{result.profile.name}</b> · Read from{" "}
                  {SOURCES[result.description_source] || "the job description"}. The score is
                  CVMaker's own estimate and does not change as you tick.
                </p>
              </section>

              {result.jobYears != null && result.jobYears > result.years && (
                <div className="alert info small-alert">
                  This job asks for {result.jobYears} years of experience and your resume shows {result.years}. The
                  resume keeps your real number.
                </div>
              )}

              <section>
                <h3>Already in your resume</h3>
                {matched.length === 0 && <p className="muted small">No keywords from this job yet.</p>}
                <div className="skills">
                  {matched.map((name) => (
                    <span key={name} className="tag small">
                      {name}
                    </span>
                  ))}
                </div>
              </section>

              {added.length > 0 && (
                <section>
                  <h3>Will be added</h3>
                  <KeywordList
                    items={added}
                    isTicked={addedTicked}
                    onToggle={toggle}
                    disabled={working === "download" || working === "edit"}
                  />
                </section>
              )}

              {gaps.length > 0 && (
                <section>
                  <h3>The job asks for these, but your resume does not show them</h3>
                  <p className="muted small">
                    Tick only what you have really used and could discuss in an interview. Ticked skills are added and
                    remembered for next time.
                  </p>
                  <KeywordList items={gaps} isTicked={gapTicked} onToggle={toggle} disabled={working === "download" || working === "edit"} />
                </section>
              )}

              {result.aiError && <div className="alert error small-alert">{result.aiError}</div>}
            </>
          )}

          {error && <div className="alert error small-alert">{error}</div>}
          {done && <div className="alert success small-alert">{done}</div>}
        </div>

        <div className="modal-actions">
          {!result && error && (
            <button className="btn primary" onClick={() => check()}>
              Try again
            </button>
          )}
          {result?.need_description && (
            <button
              className="btn primary"
              onClick={() => check({ text: draft.trim() })}
              disabled={!!working || !draft.trim()}
            >
              {working ? "Checking…" : "Check this description"}
            </button>
          )}
          {saved && (
            <>
              <a className="btn primary" href={saved.url} target="_blank" rel="noreferrer">
                Open in CVMaker ↗
              </a>
              <button className="btn" onClick={() => download(() => api.downloadSavedResume(job.key))} disabled={!!working}>
                {working === "download" ? "Making PDF…" : "Download PDF"}
              </button>
              <button
                className="btn link small"
                onClick={() => check({ fresh: true })}
                disabled={!!working}
                title="Your edited resume stays in CVMaker"
              >
                Start again
              </button>
            </>
          )}
          {ready && (
            <>
              <button className="btn primary" onClick={edit} disabled={!!working}>
                {working === "edit" ? "Creating…" : "Edit in CVMaker ↗"}
              </button>
              <button
                className="btn"
                onClick={() => download(() => api.downloadResume(selection()))}
                disabled={!!working}
              >
                {working === "download" ? "Making PDF…" : "Download PDF"}
              </button>
              <button className="btn" onClick={() => check({ ai: true })} disabled={!!working}>
                {working === "ai" ? "Looking…" : "Look for more keywords with AI (slower)"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
