import { useEffect, useState } from "react";
import { api } from "./api.js";
import ResumeCard from "./components/ResumeCard.jsx";
import SettingsCard from "./components/SettingsCard.jsx";
import SourcesCard from "./components/SourcesCard.jsx";
import Results from "./components/Results.jsx";
import SavedLists from "./components/SavedLists.jsx";
import ReferralSettingsCard from "./components/ReferralSettingsCard.jsx";
import ReferralModal from "./components/ReferralModal.jsx";
import ResumeModal from "./components/ResumeModal.jsx";

export default function App() {
  const [state, setState] = useState(null);
  const [tab, setTab] = useState("jobs");
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [referralJob, setReferralJob] = useState(null);
  const [resumeJob, setResumeJob] = useState(null);

  useEffect(() => {
    api.getState().then(setState).catch((e) => setError(e.message));
  }, []);

  function update(changes) {
    setState((old) => ({ ...old, ...changes }));
  }

  async function run(action, successMessage) {
    setError("");
    try {
      const result = await action();
      if (successMessage) flash(successMessage);
      return result;
    } catch (e) {
      setError(e.message);
      return null;
    }
  }

  function flash(message) {
    setNotice(message);
    setTimeout(() => setNotice(""), 2500);
  }

  async function search() {
    setSearching(true);
    setTab("jobs");
    const results = await run(() => api.search());
    if (results) update({ results });
    setSearching(false);
  }

  function removeFromResults(predicate) {
    setState((old) => ({
      ...old,
      results: { ...old.results, jobs: old.results.jobs.filter((j) => !predicate(j)) },
    }));
  }

  async function hideJob(job) {
    const list = await run(() => api.hideJob(job), "Hidden. It will not show again.");
    if (list) {
      update({ blacklist_jobs: list });
      removeFromResults((j) => j.key === job.key);
    }
  }

  async function markApplied(job) {
    const list = await run(() => api.markApplied(job), "Moved to Applied.");
    if (list) {
      update({ applied: list });
      removeFromResults((j) => j.key === job.key);
    }
  }

  async function hideCompany(name) {
    if (!window.confirm(`Hide all jobs from "${name}" from now on?`)) return;
    const list = await run(() => api.hideCompany(name), `All jobs from ${name} hidden.`);
    if (list) {
      update({ blacklist_companies: list });
      removeFromResults((j) => j.company.toLowerCase() === name.toLowerCase());
    }
  }

  if (!state) {
    return (
      <div className="loading-page">
        {error ? <div className="alert error">{error}</div> : <div className="spinner" />}
      </div>
    );
  }

  const jobs = state.results?.jobs || [];

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">JH</span>
          <div>
            <h1>Job Hunter</h1>
            <p>Jobs that match your resume, from the last {state.settings.days} day(s)</p>
          </div>
        </div>
        <button className="btn primary big" onClick={search} disabled={searching || !state.profile}>
          {searching ? "Searching…" : "Search jobs"}
        </button>
      </header>

      {error && (
        <div className="alert error" onClick={() => setError("")}>
          {error} <span className="close">×</span>
        </div>
      )}
      {notice && <div className="toast">{notice}</div>}

      <div className="layout">
        <aside className="sidebar">
          <ResumeCard profile={state.profile} run={run} onChange={(profile) => update({ profile })} />
          <SettingsCard settings={state.settings} run={run} onChange={(settings) => update({ settings })} />
          <SourcesCard sources={state.sources} run={run} onChange={(sources) => update({ sources })} />
          <ReferralSettingsCard referral={state.referral} run={run} onChange={(referral) => update({ referral })} />
        </aside>

        <main className="main">
          <nav className="tabs">
            <button className={tab === "jobs" ? "active" : ""} onClick={() => setTab("jobs")}>
              Jobs <span className="count">{jobs.length}</span>
            </button>
            <button className={tab === "applied" ? "active" : ""} onClick={() => setTab("applied")}>
              Applied <span className="count">{state.applied.length}</span>
            </button>
            <button className={tab === "hidden" ? "active" : ""} onClick={() => setTab("hidden")}>
              Hidden <span className="count">{state.blacklist_jobs.length + state.blacklist_companies.length}</span>
            </button>
          </nav>

          {tab === "jobs" && (
            <Results
              results={state.results}
              hasProfile={!!state.profile}
              searching={searching}
              onHide={hideJob}
              onApplied={markApplied}
              onHideCompany={hideCompany}
              onReferral={setReferralJob}
              onResume={setResumeJob}
            />
          )}
          {tab !== "jobs" && <SavedLists tab={tab} state={state} run={run} update={update} />}
        </main>
      </div>

      {referralJob && state.profile && (
        <ReferralModal job={referralJob} profile={state.profile} onClose={() => setReferralJob(null)} />
      )}
      {resumeJob && <ResumeModal key={resumeJob.key} job={resumeJob} onClose={() => setResumeJob(null)} />}
    </div>
  );
}
