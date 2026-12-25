async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the backend. Is it running on port 8000?");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail ? String(data.detail) : `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  getState: () => request("GET", "/api/state"),
  uploadResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("POST", "/api/resume", form);
  },
  saveProfile: (profile) => request("PUT", "/api/profile", profile),
  saveSettings: (settings) => request("PUT", "/api/settings", settings),
  addSource: (url, name) => request("POST", "/api/sources", { url, name }),
  toggleSource: (id, enabled) => request("PUT", `/api/sources/${id}`, { enabled }),
  deleteSource: (id) => request("DELETE", `/api/sources/${id}`),
  search: () => request("POST", "/api/search"),
  hideJob: (job) => request("POST", "/api/blacklist/jobs", pick(job)),
  unhideJob: (key) => request("DELETE", `/api/blacklist/jobs/${key}`),
  markApplied: (job) => request("POST", "/api/applied", pick(job)),
  unmarkApplied: (key) => request("DELETE", `/api/applied/${key}`),
  hideCompany: (name) => request("POST", "/api/blacklist/companies", { name }),
  saveReferralSettings: (settings) => request("PUT", "/api/referral-settings", settings),
  referralLinks: (job) =>
    request("POST", "/api/referrals", { company: job.company, title: job.title, company_domain: job.company_domain || "" }),
  apolloPeople: (query) => request("POST", "/api/referrals/apollo", query),
  unhideCompany: (name) => request("DELETE", `/api/blacklist/companies/${encodeURIComponent(name)}`),
};

function pick(job) {
  return { key: job.key, title: job.title, company: job.company, url: job.url };
}
