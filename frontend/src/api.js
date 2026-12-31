async function send(method, path, body) {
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

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail ? String(data.detail) : `Request failed (${response.status})`);
  }
  return response;
}

async function request(method, path, body) {
  const response = await send(method, path, body);
  return response.json().catch(() => ({}));
}

async function requestFile(method, path, body, fallbackName) {
  const response = await send(method, path, body);
  const filename = filenameFrom(response.headers.get("Content-Disposition")) || fallbackName;
  return { blob: await response.blob(), filename };
}

function filenameFrom(header) {
  const encoded = /filename\*=UTF-8''([^;]+)/i.exec(header || "");
  if (encoded) {
    try {
      return decodeURIComponent(encoded[1].trim());
    } catch {
      // Badly encoded name: use the plain one below.
    }
  }
  const plain = /filename="([^"]+)"|filename=([^;]+)/i.exec(header || "");
  return plain ? (plain[1] || plain[2]).trim() : "";
}

export function saveFile({ blob, filename }) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  // Safari needs the URL for a moment after the click.
  setTimeout(() => URL.revokeObjectURL(url), 10000);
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
  checkResume: (query) => request("POST", "/api/cv/check", query),
  editResume: (query) => request("POST", "/api/cv/edit", query),
  downloadSavedResume: (key) => requestFile("POST", "/api/cv/saved/download", { key }, "resume.pdf"),
  downloadResume: (query) => requestFile("POST", "/api/cv/download", query, "resume.pdf"),
  unhideCompany: (name) => request("DELETE", `/api/blacklist/companies/${encodeURIComponent(name)}`),
};

function pick(job) {
  return { key: job.key, title: job.title, company: job.company, url: job.url };
}
