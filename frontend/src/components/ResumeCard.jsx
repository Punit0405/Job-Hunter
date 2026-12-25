import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import TagInput from "./TagInput.jsx";

export default function ResumeCard({ profile, run, onChange }) {
  const fileInput = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [draft, setDraft] = useState(profile);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setDraft(profile);
    setDirty(false);
  }, [profile]);

  async function upload(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    setUploading(true);
    const result = await run(() => api.uploadResume(file), "Resume read. Check the skills and keywords below.");
    if (result) onChange(result);
    setUploading(false);
  }

  function editContact(field, value) {
    setDraft({ ...draft, contact: { ...(draft.contact || {}), [field]: value } });
    setDirty(true);
  }

  function edit(field, value) {
    setDraft({ ...draft, [field]: value });
    setDirty(true);
  }

  async function save() {
    const result = await run(
      () =>
        api.saveProfile({
          skills: draft.skills,
          keywords: draft.keywords,
          experience_years: Number(draft.experience_years) || 0,
          contact: {
            name: draft.contact?.name || "",
            email: draft.contact?.email || "",
            phone: draft.contact?.phone || "",
            linkedin: draft.contact?.linkedin || "",
          },
        }),
      "Profile saved."
    );
    if (result) onChange(result);
  }

  return (
    <section className="card">
      <div className="card-head">
        <h2>1. Your resume</h2>
        {profile && (
          <button className="btn link" onClick={() => fileInput.current.click()}>
            Replace
          </button>
        )}
      </div>

      <input ref={fileInput} type="file" accept=".pdf,.docx,.txt,.md" hidden onChange={upload} />

      {!profile && (
        <div className="dropzone" onClick={() => fileInput.current.click()}>
          {uploading ? "Reading resume…" : "Click to upload your resume (PDF, DOCX or TXT)"}
        </div>
      )}

      {profile && draft && (
        <>
          <p className="muted small">📄 {profile.file_name}</p>

          <label>Search keywords (job titles to search)</label>
          <TagInput values={draft.keywords} onChange={(v) => edit("keywords", v)} placeholder="Add a job title…" />

          <label>Your skills (used to rank jobs)</label>
          <TagInput values={draft.skills} onChange={(v) => edit("skills", v)} placeholder="Add a skill…" />

          <label>Years of experience</label>
          <input
            type="number"
            min="0"
            max="40"
            value={draft.experience_years}
            onChange={(e) => edit("experience_years", e.target.value)}
          />

          <details className="contact-details">
            <summary>Your details (used in email signatures)</summary>
            <input value={draft.contact?.name || ""} onChange={(e) => editContact("name", e.target.value)} placeholder="Full name" />
            <input value={draft.contact?.email || ""} onChange={(e) => editContact("email", e.target.value)} placeholder="Email" />
            <input value={draft.contact?.phone || ""} onChange={(e) => editContact("phone", e.target.value)} placeholder="Phone" />
            <input
              value={draft.contact?.linkedin || ""}
              onChange={(e) => editContact("linkedin", e.target.value)}
              placeholder="LinkedIn profile URL"
            />
          </details>

          {dirty && (
            <button className="btn primary full" onClick={save}>
              Save profile
            </button>
          )}
        </>
      )}
    </section>
  );
}
