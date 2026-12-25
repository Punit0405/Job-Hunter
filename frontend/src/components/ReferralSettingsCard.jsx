import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function ReferralSettingsCard({ referral, run, onChange }) {
  const [college, setCollege] = useState(referral.college);
  const [apiKey, setApiKey] = useState("");

  useEffect(() => setCollege(referral.college), [referral.college]);

  async function save() {
    const result = await run(
      () => api.saveReferralSettings({ college, apollo_api_key: apiKey ? apiKey : null }),
      "Referral settings saved."
    );
    if (result) {
      onChange(result);
      setApiKey("");
    }
  }

  async function removeKey() {
    const result = await run(() => api.saveReferralSettings({ college, apollo_api_key: "" }), "Apollo key removed.");
    if (result) onChange(result);
  }

  const dirty = college !== referral.college || apiKey;

  return (
    <section className="card">
      <div className="card-head">
        <h2>4. Referrals</h2>
      </div>

      <label>Your college (to find alumni)</label>
      <input value={college} onChange={(e) => setCollege(e.target.value)} placeholder="e.g. NIT Trichy" />

      <label>Apollo.io API key (optional)</label>
      {referral.apollo_key_set ? (
        <div className="copy-row">
          <span className="pill green">Key saved</span>
          <button className="btn link small" onClick={removeKey}>
            Remove
          </button>
        </div>
      ) : (
        <input
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder="Paste your Apollo API key"
        />
      )}
      <p className="muted small">
        Free to use (0 credits). In Apollo: Settings → Integrations → API → create a key with People Search access.
        Stays on your computer.
      </p>

      {dirty && (
        <button className="btn primary full" onClick={save}>
          Save
        </button>
      )}
    </section>
  );
}
