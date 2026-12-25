import { useEffect, useState } from "react";
import { api } from "../api.js";
import TagInput from "./TagInput.jsx";

const DAY_OPTIONS = [1, 2, 3, 5, 7, 14, 30];

export default function SettingsCard({ settings, run, onChange }) {
  const [draft, setDraft] = useState(settings);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setDraft(settings);
    setDirty(false);
  }, [settings]);

  function edit(field, value) {
    setDraft({ ...draft, [field]: value });
    setDirty(true);
  }

  async function save() {
    const result = await run(
      () =>
        api.saveSettings({
          ...draft,
          days: Number(draft.days),
          min_score: Number(draft.min_score),
          max_pages: Number(draft.max_pages),
        }),
      "Settings saved."
    );
    if (result) onChange(result);
  }

  return (
    <section className="card">
      <div className="card-head">
        <h2>2. Search settings</h2>
      </div>

      <label>Posted in the last</label>
      <select value={draft.days} onChange={(e) => edit("days", e.target.value)}>
        {DAY_OPTIONS.map((d) => (
          <option key={d} value={d}>
            {d} {d === 1 ? "day" : "days"}
          </option>
        ))}
      </select>

      <label>Locations</label>
      <TagInput
        values={draft.locations}
        onChange={(v) => edit("locations", v)}
        placeholder="e.g. India, Pune, Bangalore"
      />

      <label className="checkbox">
        <input
          type="checkbox"
          checked={draft.include_remote}
          onChange={(e) => edit("include_remote", e.target.checked)}
        />
        Include remote jobs
      </label>

      <label>
        Minimum match score: <b>{draft.min_score}%</b>
      </label>
      <input
        type="range"
        min="0"
        max="90"
        step="5"
        value={draft.min_score}
        onChange={(e) => edit("min_score", e.target.value)}
      />

      <label>Skip jobs whose title has these words</label>
      <TagInput
        values={draft.exclude_words}
        onChange={(v) => edit("exclude_words", v)}
        placeholder="e.g. intern, sales"
      />

      <label>Pages per search (more = slower)</label>
      <select value={draft.max_pages} onChange={(e) => edit("max_pages", e.target.value)}>
        {[1, 2, 3, 4, 5].map((p) => (
          <option key={p} value={p}>
            {p}
          </option>
        ))}
      </select>

      {dirty && (
        <button className="btn primary full" onClick={save}>
          Save settings
        </button>
      )}
    </section>
  );
}
