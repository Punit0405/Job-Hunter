# PRD: Automated Job Applier with n8n

| | |
|---|---|
| Status | Draft v1 |
| Date | 2026-12-22 |
| Builds on | Job Hunter (this repo): resume parsing, multi-portal search, match scoring, blacklist |
| Goal | Go from "search and apply by hand" to "approve on your phone, and the system applies" |

---

## 1. Problem

Job Hunter already finds jobs that match your resume. What's still manual and slow:

1. Running the search every day
2. Opening each job and reading the full description to decide
3. Writing a cover letter or tailored summary for each job
4. Filling the same application form fields again and again (name, notice period, CTC, links)
5. Keeping track of where you applied and following up

## 2. Goal and non-goals

**Goals**
- Search every day without you, and send only new, high-fit jobs
- For each job: a short fit summary, a tailored cover letter, and answers to common questions
- One-tap **Approve / Skip** on Telegram (or Slack or email)
- Auto-submit where it is safe and allowed: email applications and company ATS forms (Greenhouse, Lever, Ashby)
- Everything else (LinkedIn, Naukri, Indeed): give you a ready-made "apply pack" plus the link. You click Apply, with everything pre-written.
- One tracker (a Google Sheet or Postgres table) of every job and its status
- Follow-up reminders after 7 days

**Non-goals (on purpose)**
- **No bots logged into LinkedIn or Naukri accounts.** Their terms forbid automation, they detect it, and banned accounts are a real risk. Your LinkedIn account matters more than saving 2 minutes per application.
- No captcha solving
- No applying without your approval (at least in Phase 1 and 2)
- No inventing experience or skills you don't have

## 3. Users and core flow

One user: you.

```
Every morning 9:00
   │
   ▼
[n8n] Job Hunter /api/search ─► new jobs with score ≥ 60
   │
   ▼
[n8n] For each job: fetch the full description ─► LLM: fit check + cover letter + answers
   │
   ▼
[n8n] Save to tracker (status = "ready")  ─► Telegram message: Approve ✅ / Skip ❌ / Open 🔗
   │
   ├── Skip ─► Job Hunter blacklist (never shown again)
   │
   └── Approve ─► route by apply type
         ├── email   ─► Gmail: send cover letter + resume PDF          ─► status = applied
         ├── ats     ─► Apply Worker (Playwright) fills the form ─► screenshot ─► status = applied / needs_manual
         └── portal  ─► Telegram: "Apply pack" (link + cover letter + answers) ─► you tap "Done" ─► status = applied
   │
   ▼
Day +7: no reply ─► reminder with a follow-up message draft
```

## 4. What to build (the 5 pieces)

| # | Piece | Tech | Why |
|---|---|---|---|
| 1 | **Job Hunter API additions** | Python / FastAPI (this repo) | n8n needs "new jobs only", job status and blacklist endpoints |
| 2 | **n8n workflows** (6) | n8n (self-hosted, Docker) | Scheduling, routing, approvals, email, tracker |
| 3 | **Apply Worker** | Python + Playwright + FastAPI, small service | n8n can't fill multi-page web forms. This service does, one adapter per ATS. |
| 4 | **Tracker** | Google Sheets first, Postgres later | See and edit everything in one place |
| 5 | **Candidate answers file** | JSON | Answers for common form fields |

### 4.1 Job Hunter API additions

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/search?source=n8n` | Same search as the button. Returns jobs. (The UI still only searches when you click. This route is only for n8n, and you turn it on.) |
| GET | `/api/jobs/new?since=<iso>&min_score=60` | Only jobs not seen in an earlier run and not hidden or applied |
| GET | `/api/jobs/{key}` | One job with its full stored data |
| POST | `/api/jobs/{key}/status` | `{status: ready, approved, applied, skipped, needs_manual, interview, rejected}` |
| POST | `/api/blacklist/jobs` | Already exists |
| GET | `/api/profile/full` | Resume text + skills + years (for the LLM prompt) |

Add a `seen_jobs` map to `store.json` (`key → first_seen_at`) so "new" works.
Protect these routes with a header token (`X-API-Key`) when n8n runs on another machine.

### 4.2 Candidate answers file (`candidate.json`)

```json
{
  "full_name": "…", "email": "…", "phone": "+91…",
  "location": "Pune, India", "willing_to_relocate": true,
  "linkedin": "https://linkedin.com/in/…", "github": "…", "portfolio": "…",
  "total_experience_years": 5, "notice_period_days": 30,
  "current_ctc_lpa": 0, "expected_ctc_lpa": 0,
  "work_authorization": { "India": "Citizen", "US": "Requires sponsorship" },
  "gender": "prefer not to say", "veteran": "no", "disability": "prefer not to say",
  "resume_pdf_path": "/data/resume.pdf",
  "default_answers": {
    "why_this_company": "LLM", "how_did_you_hear": "Company careers page"
  }
}
```

### 4.3 Tracker columns (Google Sheet "Applications")

`job_key | found_at | source | company | title | location | url | score | apply_type (email/ats/portal) | fit_summary | cover_letter | status | approved_at | applied_at | proof (screenshot URL / email id) | follow_up_at | notes`

## 5. n8n workflows (node by node)

### WF1: Discover (Schedule)
1. **Schedule Trigger**: every day at 09:00 (and 18:00 if you want)
2. **HTTP Request**: `POST {JOB_HUNTER}/api/search?source=n8n`
3. **HTTP Request**: `GET /api/jobs/new?min_score=60`
4. **IF**: no jobs → stop
5. **Split In Batches** (size 5)
6. **Execute Workflow** → WF2 for each job

### WF2: Enrich and Tailor
1. **HTTP Request**: GET the job URL (HTML)
   - Greenhouse, Lever and Ashby: use their public JSON APIs (as in `backend/sources/company_boards.py`)
   - LinkedIn and Naukri: skip fetching (blocked); use title + company only
2. **Code node**: strip HTML, find an apply email (`/[\w.+-]+@[\w-]+\.[\w.]+/` near "send your resume / apply"), decide `apply_type`:
   - email found → `email`
   - URL host is greenhouse / lever / ashby → `ats`
   - otherwise → `portal`
3. **Anthropic (Claude) node / HTTP Request to the Messages API**: one call that returns JSON (use structured outputs):
   ```json
   { "fit": "strong|ok|weak", "fit_reasons": ["…"], "missing_skills": ["…"],
     "cover_letter": "≤180 words", "email_subject": "…",
     "answers": { "why_this_company": "…", "why_you": "…" } }
   ```
   System prompt rules: "Use only facts from the resume. Never invent years, titles, companies or skills. If a requirement is missing, leave it out; don't claim it."
4. **IF** `fit == weak` → set status `skipped`, call the Job Hunter blacklist, stop
5. **Google Sheets: Append row** (status `ready`)
6. **Execute Workflow** → WF3

### WF3: Approve (Telegram)
1. **Telegram: Send message**, with inline buttons:
   `🟢 87% · Backend Engineer – Acme (Bangalore) · email apply`
   `Why: Python, FastAPI, AWS match; missing: Go`
   Buttons: `✅ Approve` `❌ Skip` `🔗 Open` `📝 See letter`
2. Callback data = `approve:<job_key>` / `skip:<job_key>`
3. A separate **Telegram Trigger** workflow receives the button presses:
   - `skip` → Job Hunter blacklist + sheet status `skipped`
   - `approve` → sheet status `approved` → **Execute Workflow** WF4
4. No answer in 48 h → status `expired` (WF6 cleans up)

### WF4: Apply (router)
**Switch** on `apply_type`:

- **email**
  1. **Read Binary File**: resume PDF
  2. **Gmail: Send** (to the found address, subject from the LLM, cover letter as body, resume attached)
  3. Sheet: status `applied`, proof = Gmail message id
- **ats**
  1. **HTTP Request** → Apply Worker `POST /apply` with `{url, candidate, cover_letter, answers}`
  2. Worker returns `{status: "submitted" | "needs_manual", screenshot_url, unanswered_fields: [...]}`
  3. `submitted` → sheet `applied`; `needs_manual` → Telegram "finish this one yourself" + link + the questions it couldn't answer
- **portal** (LinkedIn, Naukri, Indeed…)
  1. Telegram: "Apply pack": link, cover letter, answers to copy and paste, and a `✅ Done` button
  2. `Done` → sheet `applied` + Job Hunter `/api/applied`

Daily cap: a **Code node** counts today's `applied` rows. Over 20 → hold the rest until tomorrow.

### WF5: Follow up (Schedule, daily)
1. Sheet rows where `status = applied` and `applied_at` is 7 days ago and there's no reply
2. LLM: a 3-line polite follow-up draft (to a recruiter or LinkedIn message)
3. Telegram: reminder + draft
4. Optional: **Gmail Trigger** looks for replies from the company domain → status `responded`

### WF6: Errors and housekeeping
- n8n **Error Trigger** → Telegram "WF2 failed for job X: <message>"
- Weekly: Telegram summary (found / approved / applied / responded, top sources)

## 6. Apply Worker (the only hard part)

A small Python service, separate from Job Hunter:

```
apply-worker/
  main.py            FastAPI: POST /apply, GET /health
  adapters/
    greenhouse.py    fills boards.greenhouse.io / job-boards.greenhouse.io forms
    lever.py         jobs.lever.co/<co>/<id>/apply
    ashby.py         jobs.ashbyhq.com/<co>/<id>/application
  field_mapper.py    label text → candidate.json key ("Notice period" → notice_period_days)
  llm_answer.py      free-text questions → LLM, using the resume and job description
```

Rules:
- **Headful in dev, headless in prod.** Save a screenshot before submitting and after submitting.
- **`dry_run=true` by default**: fill everything, screenshot, **don't click submit**. Turn on real submission per ATS once you trust it.
- If the worker sees a captcha, login wall, or a required field it can't map → return `needs_manual`. **Never guess.**
- One application at a time, with a random 20–60 s gap between them.
- Workday, iCIMS, Taleo and SuccessFactors need accounts and multi-step flows. Leave them as `portal` (manual) until Phase 4.

Why Greenhouse, Lever and Ashby: they are public application forms meant for any candidate, with no login, simple fields, and very common at startups and product companies. They cover a large share of the "company careers page" jobs.

## 7. LLM choice and cost

| Task | Model | Notes |
|---|---|---|
| Fit check + cover letter + answers | Claude Opus 5.5 (`claude-opus-5-5`) | Best writing quality. About 4k tokens in and 600 out per job, which is about $0.03 per job at $4 / $20 per million tokens. |
| Cheaper option, if you want it | Claude Sonnet 5.5 (`claude-sonnet-5-5`) or Claude Haiku 5.5 (`claude-haiku-5-5`) | Sonnet is about half the price. Haiku is very cheap for pass/fail fit checks. |

- 30 jobs a day × $0.03 ≈ **$1 a day, about $25–30 a month** on Opus 5.5
- Put the resume and rules in the system prompt and turn on prompt caching. They're the same for every job, so repeated input gets much cheaper.
- Credentials: an Anthropic API key, stored in an n8n credential, never in the workflow JSON
- Ask for JSON with structured outputs (`output_config.format`) so the n8n Code node can parse it reliably

## 8. Setup and deployment

```yaml
# docker-compose.yml (sketch)
services:
  n8n:
    image: n8nio/n8n
    ports: ["5678:5678"]
    environment:
      - GENERIC_TIMEZONE=Asia/Kolkata
      - N8N_BASIC_AUTH_ACTIVE=true
    volumes: ["./n8n_data:/home/node/.n8n"]
  job-hunter:
    build: ./job-hunter
    ports: ["8000:8000"]
  apply-worker:
    build: ./apply-worker
    ports: ["8100:8100"]
  postgres:            # Phase 3, replaces Google Sheets
    image: postgres:16
```

- Run it on your laptop first. Move it to a small VPS (about $5–6 a month) when you want it to run while the laptop is off.
- Telegram bot: create one with @BotFather, put the token in an n8n credential, and allow only your chat id.
- Gmail: an n8n Google OAuth credential, with send scope only.

## 9. Phased plan

| Phase | Time | Deliverable | Done when |
|---|---|---|---|
| **0** | Done | Job Hunter: search, score, blacklist, UI | ✅ |
| **1: Daily digest** | 2–3 days | Job Hunter `/api/jobs/new` + WF1 + Telegram list of new jobs | You get a morning message with new matches only |
| **2: Tailoring + approval** | 3–4 days | WF2 + WF3 + Google Sheet tracker + "Apply pack" for portal jobs | Every job comes with a cover letter and Approve/Skip; Skip blacklists it |
| **3: Email auto-apply** | 1–2 days | WF4 email branch, daily cap, WF6 errors | Approved email jobs are sent with your resume, and proof is logged |
| **4: ATS auto-apply** | 1–2 weeks | Apply Worker: Greenhouse → Lever → Ashby, dry run first | 20 dry runs look right in screenshots, then turn on submit per ATS |
| **5: Follow-ups + insights** | 2 days | WF5, reply detection, weekly report | Reminders arrive and the weekly stats look right |

Start with Phases 1–3. They give most of the value with little risk.

## 10. Success metrics

- Time per application: from about 10 min down to under 1 min (approve tap)
- Applications within 24 h of the job being posted: over 70%
- Wrong or false claims in cover letters: 0 (spot-check 1 in 10)
- `needs_manual` rate for ATS jobs: under 30% after tuning
- Response rate tracked per source, so you know which portals are worth it

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Account bans on LinkedIn or Naukri | Never automate logged-in portals. Use apply packs plus a manual click. |
| LLM makes up experience | Strict prompt, facts only from the resume, spot checks, approval before sending |
| Wrong form answers (CTC, notice period) | Use `candidate.json` for all factual fields. The LLM only writes free text. |
| Applying to the same job twice | Job key + tracker check before applying. `applied` jobs are hidden in Job Hunter. |
| Spamming one company | Max 2 applications per company per 30 days (Code node check) |
| Scraper breaks (site changes) | Job Hunter shows a per-portal status. WF6 alerts when a source finds 0 for 3 days. |
| Personal data leak | Run it yourself, credentials in n8n's encrypted store, Telegram bot locked to your chat id |

## 12. Open questions for you

1. Telegram or Slack or WhatsApp for approvals? (Telegram is easiest in n8n.)
2. Google Sheets (easy to look at) or Postgres (sturdier) as the tracker?
3. One resume, or a few variants (backend / full-stack) for the LLM to choose from?
4. Daily cap: 10, 20, or 30 applications?
5. Should "strong fit + email apply" ever skip approval (Phase 5+)?

## 13. First tasks (in order)

1. Add `seen_jobs` and `GET /api/jobs/new` to Job Hunter, plus an `X-API-Key` check
2. Start n8n in Docker, then build WF1 and test it manually
3. Create the Telegram bot and send the WF1 digest
4. Write `candidate.json`
5. Build WF2 with the LLM node, check 10 outputs by hand, and tune the prompt
6. Build WF3 approvals and the Sheet
7. Build the WF4 email branch with the daily cap
8. Start the Apply Worker with the Greenhouse adapter in dry-run mode
