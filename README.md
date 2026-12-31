# Job Hunter

Upload your resume, click **Search jobs**, and get jobs from the last N days that match your resume. Each job has an **Apply** link to its page. You check it and apply yourself.

## Start it

**With resume downloads (Job Hunter + CVMaker), on WSL / Linux / Mac**
```bash
./start-all.sh
```
This starts both apps, and Ctrl+C stops both. It needs Docker running, and the `CVMaker` folder next to this one (or set `CVMAKER_DIR`). The first run takes a few minutes. See [Moving to another computer](#moving-to-another-computer).

**Job Hunter only, on WSL / Linux / Mac**
```bash
./start.sh
```

**Windows (normal command prompt)**: double-click `start.bat`

Then open http://localhost:8000

You need Python 3.10+ and Node.js 16+.

### Developer mode (UI reloads as you edit)
```bash
# terminal 1
cd backend && python3 -m uvicorn app:app --reload --port 8000
# terminal 2
cd frontend && npm run dev      # open http://localhost:5173
```

## How to use

1. **Upload your resume** (PDF, DOCX or TXT). It finds your skills, job titles and years of experience.
2. Check the **search keywords** (job titles that get searched) and **skills** (used to rank jobs). Edit them and click *Save profile*.
3. In **Search settings**, set *Posted in the last N days*, locations, remote, and the minimum match score.
4. Turn job portals on or off. Paste any extra link with **Add link**.
5. Click **Search jobs**. Searching only runs when you click this button.
6. On each job:
   - **Apply ↗** opens the job page
   - **✓ Applied** moves it to the Applied tab. It won't show in results again.
   - **Hide** blacklists the job. It never shows again.
   - **Hide company** blacklists every job from that company.

You can undo any of these in the **Applied** and **Hidden** tabs.

## Resume for each job (⬇ Download resume button)

The button reads the job description, then CVMaker picks your best-fitting profile, puts the most relevant skills and bullets first, and makes a PDF. Before you download, a window shows:

- **Already in your resume**: job keywords you already have
- **Will be added**: keywords your CVs prove but this one does not say (MongoDB → NoSQL), with the reason. Untick any you do not want.
- **Not in your resume**: tick the ones you have really used. They are added and remembered for the next job. Unticked ones are never added.

Then choose:

- **Edit in CVMaker**: creates this resume in CVMaker, linked to the job, and opens the editor in a new tab. Change keywords and text there, then download it from either app. Clicking *Download resume* on the same job later brings back your edited version. *Start again* makes a new one and leaves the old one in CVMaker.
- **Download PDF**: gives you the PDF straight away, without saving it in CVMaker.

Bullets, titles and dates are never rewritten for you. To change them for every job, edit the profile in CVMaker at http://localhost:3000.

If a site does not share the description (LinkedIn often limits this), the window asks you to paste it. Jobs from a search made before this feature may also ask; search again to fix that.

## Moving to another computer

1. Install Docker Desktop, Python 3.10+ and Node.js 16+. On a Mac: `brew install python node`.
2. Copy the `job-hunter` and `CVMaker` folders, side by side. Copy them rather than using `git clone`: your resume, settings and applied jobs are in `backend/data/`, and your first CVMaker profiles are in `CVMaker/seed/`. Neither is in git.
3. Profiles you edited in CVMaker live in Docker, not in the folder. Use **Back up** in CVMaker on the old computer and **Restore** on the new one.
4. Run `bash start-all.sh` (`bash` is needed if copying lost the "executable" flag). Packages built for the old computer are replaced automatically.

If a port is taken: `CVMAKER_PORT=3100 PORT=8100 ./start-all.sh`

## Referrals (✉ Referral button)

Each job has a **✉ Referral** button. It opens a window with:

**Email templates** for that exact job, filled with your name, matching skills, experience and the job link:
- **Referral email**: to an employee, asking for a referral
- **LinkedIn note**: a connection request under 300 characters, with a character counter
- **Recruiter email**
- **Follow-up**

Type the person's first name and the template updates. You can edit the text, then use **Copy message**, **Copy subject + message** or **Open in Gmail**. Your signature comes from *Your resume → Your details*, which is filled in from the resume. Check it once.

**Find people to ask**:
- LinkedIn searches for people at that company in your role, recruiters, engineering managers, alumni from your college, and recent hiring posts
- a Google search for LinkedIn profiles, and an Apollo search link (uses your Apollo login in the browser)
- **Apollo.io people search** (optional): add your Apollo API key in the *4. Referrals* card. Then enter the company domain (it is guessed for you) and click **Find**. You get the names and titles of employees, engineers, recruiters or managers. **Use name** puts their first name in the template, and **LinkedIn ↗** searches for that person.
  - Apollo's free People Search uses 0 credits. It shows first names, a partly hidden last name and titles. It does **not** give emails or LinkedIn URLs, which is why each person gets a LinkedIn search link.
  - Get a key in Apollo: Settings → Integrations → API → create a key with People Search (`mixed_people/api_search`) access. Free Apollo accounts need to be registered with a work email.
  - The key stays in `backend/data/store.json` on your computer and is never sent back to the browser.

## Portals

| Portal | How |
|---|---|
| LinkedIn | Public job search (no login). Matched on title, because LinkedIn limits reading full descriptions. |
| Hirist | Hirist's job search data, including skill tags and experience range |
| Wellfound | Role pages (India and remote) |
| Remotive, RemoteOK, Himalayas, Jobicy, We Work Remotely | Public remote-job feeds |
| Naukri, Indeed, Foundit, Instahyre, Cutshort | **Link only.** These sites block scripts with captchas. You get one-click search links, already filtered by your keywords and days. |

**Add link** works with:
- a LinkedIn search URL (`linkedin.com/jobs/search?keywords=django&location=Pune`) or a Hirist search URL
- company job boards: `boards.greenhouse.io/<company>`, `jobs.lever.co/<company>`, `jobs.ashbyhq.com/<company>`
- RSS job feeds
- most company career pages, read through standard job markup or job links on the page

If one portal fails (blocked, slow, down), the others still return results. Click **Show portal details** to see what happened with each one.

## How the match score works (0–100)

- **Title (up to 40):** the job title contains one of your search keywords or resume titles
- **Skills (up to 50):** how many of your skills appear in the job's title, tags or description
- **Experience (+10 or excluded):** the job is removed if it asks for more than your years + 2
- **Seniority (−20):** a "Senior/Lead" title when you have under 4 years

Jobs below your minimum score are not shown.

## Where data is stored

`backend/data/store.json` holds your profile, settings, portals, hidden jobs, hidden companies applied jobs and the skills you confirmed. `backend/data/last_results.json` holds the last search. Delete the folder to start fresh.

## Files

```
backend/
  app.py            API routes
  search.py         runs all portals in parallel, filters and ranks
  matcher.py        match score, date, location and experience filters
  descriptions.py   finds the full description of one job
  cvmaker.py        talks to CVMaker
  resume.py         reads the resume and finds skills, titles, years and contact details
  referrals.py      LinkedIn referral links and Apollo people search
  skills.py         skill list, job titles, Indian cities
  storage.py        JSON storage and default portals and settings
  sources/          one file per portal
frontend/src/
  App.jsx           page layout and actions
  components/       resume, settings, portals, results, job card, referral modal
  templates.js      referral, LinkedIn, recruiter and follow-up email templates
docs/
  N8N_AUTO_APPLY_PRD.md   plan for automatic applying with n8n
```
