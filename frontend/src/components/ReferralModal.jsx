import { useEffect, useState } from "react";
import { api } from "../api.js";
import { TEMPLATE_TYPES, buildTemplate } from "../templates.js";

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return ok;
  }
}

export default function ReferralModal({ job, profile, onClose }) {
  const [type, setType] = useState("referral");
  const [recipient, setRecipient] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [copied, setCopied] = useState("");

  const [info, setInfo] = useState(null);
  const [domain, setDomain] = useState("");
  const [group, setGroup] = useState("engineers");
  const [apollo, setApollo] = useState(null);
  const [apolloError, setApolloError] = useState("");
  const [apolloLoading, setApolloLoading] = useState(false);

  useEffect(() => {
    const template = buildTemplate(type, job, profile, recipient);
    setSubject(template.subject);
    setBody(template.body);
  }, [type, recipient, job, profile]);

  useEffect(() => {
    api
      .referralLinks(job)
      .then((data) => {
        setInfo(data);
        setDomain(data.domain);
      })
      .catch((e) => setApolloError(e.message));
  }, [job]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function copy(what, text) {
    if (await copyText(text)) {
      setCopied(what);
      setTimeout(() => setCopied(""), 1500);
    }
  }

  async function findOnApollo() {
    setApolloLoading(true);
    setApolloError("");
    setApollo(null);
    try {
      setApollo(await api.apolloPeople({ company: job.company, domain, group }));
    } catch (e) {
      setApolloError(e.message);
    }
    setApolloLoading(false);
  }

  const gmailUrl =
    "https://mail.google.com/mail/?view=cm&fs=1" +
    `&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <div>
            <h2>Ask for a referral</h2>
            <p className="muted small">
              {job.title} · <b>{job.company}</b>
            </p>
          </div>
          <button className="btn icon" onClick={onClose} title="Close">
            ×
          </button>
        </div>

        <div className="modal-body">
          <section className="modal-col">
            <div className="segmented">
              {TEMPLATE_TYPES.map((t) => (
                <button key={t.id} className={type === t.id ? "active" : ""} onClick={() => setType(t.id)}>
                  {t.label}
                </button>
              ))}
            </div>

            <label>Recipient's first name</label>
            <input value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="e.g. Priya" />

            {type !== "linkedin" && (
              <>
                <label>Subject</label>
                <div className="copy-row">
                  <input value={subject} onChange={(e) => setSubject(e.target.value)} />
                  <button className="btn" onClick={() => copy("subject", subject)}>
                    {copied === "subject" ? "Copied ✓" : "Copy"}
                  </button>
                </div>
              </>
            )}

            <label>
              Message
              {type === "linkedin" && (
                <span className={body.length > 300 ? "char-count over" : "char-count"}>{body.length}/300</span>
              )}
            </label>
            <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={type === "linkedin" ? 6 : 16} />

            <div className="modal-actions">
              <button className="btn primary" onClick={() => copy("body", body)}>
                {copied === "body" ? "Copied ✓" : "Copy message"}
              </button>
              {type !== "linkedin" && (
                <button className="btn" onClick={() => copy("all", `Subject: ${subject}\n\n${body}`)}>
                  {copied === "all" ? "Copied ✓" : "Copy subject + message"}
                </button>
              )}
              {type !== "linkedin" && (
                <a className="btn" href={gmailUrl} target="_blank" rel="noreferrer">
                  Open in Gmail ↗
                </a>
              )}
            </div>
            {!profile.contact?.name && (
              <p className="muted small">Tip: add your name and contact details in “Your resume” so the signature is filled in.</p>
            )}
          </section>

          <section className="modal-col">
            <h3>Find people to ask</h3>
            {!info && !apolloError && <div className="spinner small" />}
            {info && (
              <ul className="ref-links">
                {info.links.map((link) => (
                  <li key={link.url}>
                    <a href={link.url} target="_blank" rel="noreferrer">
                      {link.label} ↗
                    </a>
                    <span className="muted small">{link.hint}</span>
                  </li>
                ))}
              </ul>
            )}

            <h3 className="apollo-title">Apollo.io people search</h3>
            {info && !info.apollo_key_set && (
              <p className="muted small">
                Add your Apollo API key in the “Referrals” card (left side) to list employees here.
              </p>
            )}
            {info?.apollo_key_set && (
              <>
                <div className="apollo-form">
                  <input value={domain} onChange={(e) => setDomain(e.target.value)} placeholder="company.com" />
                  <select value={group} onChange={(e) => setGroup(e.target.value)}>
                    {Object.entries(info.groups).map(([key, label]) => (
                      <option key={key} value={key}>
                        {label}
                      </option>
                    ))}
                  </select>
                  <button className="btn primary" onClick={findOnApollo} disabled={apolloLoading || !domain}>
                    {apolloLoading ? "Searching…" : "Find"}
                  </button>
                </div>
                <p className="muted small">Check the domain is the company's real website.</p>
              </>
            )}
            {apolloError && <div className="alert error small-alert">{apolloError}</div>}
            {apollo && (
              <>
                <p className="muted small">
                  {apollo.total} people found{apollo.people.length < apollo.total ? `, showing ${apollo.people.length}` : ""}.
                </p>
                <ul className="people">
                  {apollo.people.map((person, i) => (
                    <li key={`${person.name}-${i}`}>
                      <div>
                        <b>{person.name}</b>
                        <span className="muted small"> · {person.title || "No title"}</span>
                        {person.has_email && <span className="pill green">email on Apollo</span>}
                      </div>
                      <div className="people-actions">
                        <button className="btn small" onClick={() => setRecipient(person.first_name)}>
                          Use name
                        </button>
                        <a className="btn small" href={person.linkedin_search} target="_blank" rel="noreferrer">
                          LinkedIn ↗
                        </a>
                      </div>
                    </li>
                  ))}
                </ul>
                {apollo.people.length === 0 && <p className="muted small">No one found. Try another group or domain.</p>}
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
