# Services Map — What Muse Does for Ahmad → What ForwardForge Provides

> Built 2026-12-25 from a full inventory of **40 chats** (1 main + 39 side/connection
> chats, 5 archived), each deep-sampled (newest 20 turns + older page where present),
> corroborated against `~/MEMORY.md`, `~/memory/topics/*.md` and 17 goal workspaces.
> Date range seen: **14–25 Dec 2026** (first day to today). Services only are
> summarized here — no private content, passwords, OTPs or identifiers.
> Status key: **REAL** = working in ForwardForge today, tested ·
> **UPGRADE** = added in the v2 upgrade (connectors/scheduler/deploy/safety) ·
> **ROADMAP** = needs a connector/adapter, specified in `templates/` ·
> **CANNOT** = cannot honestly replicate free on a PC, reason given.

## The deep conclusion first

Ahmad does not use Muse as a chatbot. He uses it as a **delegate-everything
operating system for income and proof-of-work**: one instruction ("you handle
it") becomes scheduled, autonomous, account-safe execution across ~15 platforms,
with honest live/prepared/blocked reporting in Urdu/English, summary first, at
shuffled human-like PKT times, while he sleeps or is away. Every engine follows
the same pattern:

1. **Research first, strategy second** — deep market/GitHub/competitor research,
   ranked options, honest arithmetic, then he locks the plan.
2. **Clean blocks, exact order, never interleave** — series, gigs, catalogs,
   projects and applications move in ordered blocks with caps and spacing.
3. **Account defense overrides speed** — human pace, gentle CAPTCHA conduct,
   stop-on-warning, no fake engagement, no refresher/bot tricks, secure
   sign-in routes only, credentials never in chat.
4. **Proof over claims** — "jo dikhta hai, wo bikta hai": real projects, demos,
   measured numbers, verified read-back before anything is called live.
5. **Honest status, never silent** — submitted vs prepared vs blocked vs
   uncertain; could-not-check is never reported as empty; blockers immediately.
6. **Proactive follow-through** — next step prepared before asking; reminders,
   expiry alerts, reserve queues, tomorrow's buffer built today.
7. **Memory of rules** — language (Urdu script/English, never Devanagari),
   PKT 12-hour timings, location integrity, CV-exact profiles, salary bands,
   exclusions — applied without being re-told.

**Design principles ForwardForge must follow to provide the same services:**
free local default that never silently spends; optional BYO-key API boost;
planner → specialist agents → approval gates → verified read-back; durable
SQLite state so work resumes; scheduler with shuffled minutes + clean-block
sequencing; connectors that act only in the user's own signed-in accounts with
per-action approval and dry-run preview; Urdu/English summary-first reporting;
budget/loop guards; secret redaction; every claim labelled real vs roadmap.

## Service-by-service map (48 distinct services)

### A. Account handling (signed-in Chrome, account-defense)
| # | Service Muse provides | Frequency | ForwardForge status |
|---|---|---|---|
| 1 | GitHub account operation: repo upload, topics, pins, live verification | Daily | **UPGRADE** — GitHub connector (env token, dry-run→approval→execute, mock-tested) |
| 2 | LinkedIn management: posts, connecting, comment replies, follow-back, analytics | Daily | **ROADMAP** — supervised browser adapter (Playwright, user's profile); template `linkedin-showcase.json` |
| 3 | Fiverr operation: gigs, inbox/orders, portfolio, presence | Multi-daily | **ROADMAP** — browser adapter; template `freelance-marketplace-ops.json` |
| 4 | Upwork operation: Catalog, profile, invitations, zero-spend strategy | Multi-daily | **ROADMAP** — browser adapter; same template |
| 5 | TikTok/YouTube/Facebook content operation: upload, schedule, playlists, AI labels | Daily pipelines | **ROADMAP** — browser adapter + official APIs where available; template `content-series-pipeline.json` |
| 6 | Job-board accounts (Rozee, Bayt, GulfTalent, Naukrigulf, Mourjan, Indeed) | Daily each | **ROADMAP** — browser adapter; template `job-hunt-daily.json` |
| 7 | Employer/company-portal profiles (ATS, Gulf groups, Aramco-type) | Weekly batches | **ROADMAP** — browser adapter + form-fill from CV-exact profile store |
| 8 | Government-job portals (OTS/PTS/CTS etc.), profile completion, screening | On order | **ROADMAP** — browser adapter; template `government-jobs.json` |
| 9 | App-store developer accounts (OPPO, Samsung, Uptodown), submission, review watch | Daily checks | **ROADMAP** — browser adapter; template `app-store-launch.json` |
| 10 | Gmail operation: inbox monitoring, draft/send with approval, attachments | Daily | **ROADMAP** — Gmail API connector (user OAuth) or SMTP/IMAP; approval-gated |
| 11 | X posting queue, pinning, duplicate checks | Daily | **ROADMAP** — browser adapter / X API if user provides key |
| 12 | Sign-in clinics: diagnosing saved-login failures, secure routes, session repair | As needed | **PARTIAL REAL** — OTP login + session handling in-product; other sites = browser adapter + human step |
| 13 | WhatsApp as instruction/reporting channel | Daily | **ROADMAP** — WhatsApp Business API is paid/approved-only; free route = local web UI + notifications |

### B. Planning, scheduling, proactivity
| # | Service | Frequency | Status |
|---|---|---|---|
| 14 | Task decomposition into ordered blocks with caps/spacing | Every engine | **REAL** — DAG planner, clean-block sequencing |
| 15 | Recurring scheduled runs at shuffled human-like times | Daily/multi-daily | **UPGRADE** — local scheduler (SQLite, shuffled minutes, priorities) |
| 16 | Reserve queues / next-day buffers, self-healing missed windows | Daily | **UPGRADE** — scheduler queue; buffer policy in templates |
| 17 | Reminders & deadline/expiry alerts (interviews, closing dates) | As needed | **UPGRADE** — scheduler one-off jobs; delivery channel roadmap |
| 18 | Proactive follow-through: prep packs, drafts, next steps unasked | Daily | **PARTIAL** — templates encode next-step packs; true proactivity needs boost brain + always-on PC |
| 19 | Honest status reporting live/prepared/blocked/uncertain, counts | Every run | **REAL** — audit log, message bus, status labels in UI/CLI |
| 20 | Daily Urdu newspaper + board/charts + emailed edition | Daily | **ROADMAP** — template `daily-report-newspaper.json`; needs mail connector |
| 21 | Master recovery prompt: whole-state audit & daily sync | Daily | **PARTIAL REAL** — exportable task/state packs; full chat audit = boost brain |

### C. Building things
| # | Service | Frequency | Status |
|---|---|---|---|
| 22 | Daily AI project building: code, tests, evals, scorecard, README, demo | 3/day | **REAL** — executors generate code/tests/docs; quality scales with boost |
| 23 | Multi-agent product building (AgentForge, ForwardForge itself) | On demand | **REAL** — this product |
| 24 | Website building + free deployment (clinic site, portfolio, GitHub Pages) | On demand | **UPGRADE** — deploy dry-run plans incl. GitHub Pages; site generation via executors/templates |
| 25 | Full-stack system building (Laravel hospital system, auth, billing…) | On demand | **PARTIAL** — scaffold + starter code real; full system quality needs boost brain/human review |
| 26 | Android app building + APK packaging + store assets | Daily app run | **ROADMAP** — template `app-store-launch.json`; needs Android SDK on PC |
| 27 | AI CCTV / computer-vision systems (detection, tracking, alerts) | Project arc | **REAL (core)** — CV verification agent; full CCTV = template + OpenCV/YOLO on PC |
| 28 | Demo videos, thumbnails, covers, interface mockups, image editing | Daily | **PARTIAL** — screenshots/QC real; generation needs boost/media tools |
| 29 | Documents: PDFs, prep packs, income plans, research reports, proof packs | Weekly | **REAL (markdown/text)** — PDF rendering roadmap via local tools |
| 30 | Deployment: local, GitHub Pages, Docker, SSH plans, approval-gated | On demand | **UPGRADE** — deploy adapters with dry-run first |

### D. Content brands
| # | Service | Frequency | Status |
|---|---|---|---|
| 31 | Original series/story development, beat planning, dialogue | Daily | **ROADMAP** — template encodes structure; writing quality needs boost brain |
| 32 | AI clip generation, assembly, continuity/audio QC, thumbnails | Daily pipelines | **CANNOT (free)** — generation quota/models are paid infrastructure; assembly/QC of existing clips is local-able |
| 33 | Cross-platform release coordination in exact sequence | Daily | **ROADMAP** — scheduler + browser adapter; template provided |
| 34 | Quota/budget investigation & allocation, no-waste discipline | As needed | **REAL (pattern)** — budget hard-stop + loop guard generalize this |
| 35 | Collaborator (Muse-to-Muse) planning leadership & boundaries | Daily | **CANNOT** — no public API to another person's Muse; reserved adapter slot + exported task packs |
| 36 | Sticker/status content packs, QC, exact-order banking | Daily | **PARTIAL** — file/QC pipeline local; art generation needs boost |

### E. Career & income
| # | Service | Frequency | Status |
|---|---|---|---|
| 37 | Job screening funnel: 300+/day screen, shortlist, dedup 30 days | Daily | **ROADMAP** — browser adapter + dedup store; template `job-hunt-daily.json` |
| 38 | Tailored applications, cover letters, screening answers, CV emails | 10/day cap | **PARTIAL** — drafting local/boost; submission via browser/mail connector, approval policy configurable |
| 39 | Salary judgment, eligibility/scam filtering, deadline vigilance | Daily | **PARTIAL** — rules engine in template; judgment improves with boost |
| 40 | Interview prep: Urdu Q&A, talking lines, proof stories, mock offers | Per interview | **ROADMAP** — template `interview-prep.json`; content quality scales with boost |
| 41 | Employer email handling & interview scheduling support | Daily | **ROADMAP** — mail connector, approval-gated sending |
| 42 | Freelance strategy: gig/catalog niches, pricing tiers, FAQ, SEO | Weekly | **PARTIAL** — templates + research; execution via browser adapter |
| 43 | Income-opportunity research & legitimacy vetting (Etsy, data-selling…) | On demand | **PARTIAL** — web research needs network/boost; vetting checklist in template |
| 44 | Portfolio building/repair & link placement across platforms | On demand | **PARTIAL REAL** — site build/deploy real; placement via connectors |

### F. Research, learning, communication
| # | Service | Frequency | Status |
|---|---|---|---|
| 45 | Deep research & strategy: market, GitHub audit, competitor, hospital sites | Weekly | **PARTIAL** — GitHub/web connectors + boost brain; local mode = structured checklists |
| 46 | Personalized Urdu tutoring, line-by-line code, cheat sheets | On demand | **ROADMAP** — template `tutoring-urdu.json`; teaching quality needs boost/Ollama |
| 47 | Urdu/English(/Arabic) summary-first reporting, easy explanations | Every reply | **REAL (labels/templates)** — full fluency scales with provider |
| 48 | Memory of rules/preferences/history across chats & months | Always | **PARTIAL REAL** — local profile/rules store + audit; **CANNOT** replicate Meta's personal memory of Ahmad — user exports/imports own rules file |

### Honestly cannot replicate free on a PC
- Meta-scale brain quality, video-generation quota, Muse-to-Muse network,
  WhatsApp personal channel, always-on cloud presence while PC is off,
  personal long-term memory — each needs paid infrastructure, an official API,
  or the user's own always-on machine + boost key. ForwardForge labels these
  instead of faking them, and reserves adapter slots for when APIs open.

## What was added from this analysis
`templates/` — 10 service templates encoding Ahmad's actual engines as
runnable ForwardForge task packs (agents, steps, caps, approval gates,
connector needed, free vs boost): job-hunt-daily, linkedin-showcase,
freelance-marketplace-ops, content-series-pipeline, daily-report-newspaper,
interview-prep, app-store-launch, government-jobs, research-strategy,
tutoring-urdu. Plus this map. Existing v2 upgrade already covers scheduler,
connectors (GitHub/webhook/browser-adapter), deploy plans, safety guards.
