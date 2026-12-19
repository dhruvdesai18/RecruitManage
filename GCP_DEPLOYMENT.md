# JD Agents — GCP + GitHub Pages Deployment Plan

## What this project is

A multi-agent system that writes job descriptions starting from the
**project** a company wants to build, rather than from a job title. A
recruiter describes the project in plain language; the system works out what
team is needed and produces a precise, project-specific job description for
each role — so a recruiter doesn't need to be a domain expert in the
industry they're hiring for.

Four agents, run as a loop per role:

1. **Team Planning Agent** — decides which roles are needed and how many.
2. **Role Requirements Agent** — works out responsibilities/skills specific
   to *this* project for one role.
3. **Job Description Writer Agent** — turns requirements into a structured
   job posting.
4. **Review Agent** — checks the draft for vague language, unrealistic
   requirements, missing skills, jargon; sends it back to the writer with
   concrete revision instructions if it isn't good enough (loops until
   approved or a revision cap is hit).

The pipeline logic already exists and works (Python + LangGraph +
Gemini), currently run locally via a CLI and a Gradio UI. This doc is the
plan to turn that into a real deployed system: **backend entirely on GCP,
frontend as a static site on GitHub Pages.** Eventually this gets injected
into AutoHire — this deployment is the standalone proving ground.

## Why the architecture has to change

GitHub Pages only serves static files (HTML/CSS/JS) — it cannot run a Python
process. The current Gradio UI is a Python web server, so it **cannot** be
deployed on GitHub Pages as-is. The fix: split into two pieces.

```
┌─────────────────────────┐         HTTPS / SSE          ┌──────────────────────────┐
│   Frontend (static)     │  ──────────────────────────▶ │   Backend (Cloud Run)    │
│   GitHub Pages          │  ◀──────────────────────────  │   FastAPI + jd_agents    │
│   plain HTML/CSS/JS     │     streamed progress events  │   LangGraph pipeline     │
└─────────────────────────┘                               └──────────┬───────────────┘
                                                                       │
                                                                       ▼
                                                        ┌──────────────────────────┐
                                                        │ Gemini API (Generative   │
                                                        │ Language API) — same GCP │
                                                        │ project, key in Secret   │
                                                        │ Manager                 │
                                                        └──────────────────────────┘
```

Everything in that diagram — Cloud Run, Secret Manager, the Gemini API
itself, Artifact Registry, Cloud Build — is GCP. GitHub Pages is only hosting
static files and talking to the GCP backend over HTTPS; no non-GCP compute
or hosting is involved anywhere in the actual system.

## Components

### 1. Backend — Cloud Run

- Wrap the existing `jd_agents` pipeline (`models.py`, `state.py`, `graph.py`,
  `agents/`, `rate_limit.py` — all reused as-is) in a small **FastAPI** app.
- One endpoint, e.g. `POST /run`, that takes `{ "project_description": "...",
  "max_revisions": 2, "model": "gemini-flash-latest" }` and streams progress
  back using **Server-Sent Events (SSE)** — the same step-by-step events the
  Gradio UI currently renders (team plan decided, requirements drafted, draft
  written, review verdict, role finalized), ending with the final job
  descriptions as JSON.
- Containerized with a `Dockerfile`, pushed to **Artifact Registry**, deployed
  on **Cloud Run** (fully managed, scales to zero when idle — effectively
  free for occasional use, covered by Cloud Run's free tier: 2M requests/month,
  360k GB-seconds/month).
- CORS configured on the FastAPI app to allow requests only from the GitHub
  Pages origin (`https://<username>.github.io`).

### 2. LLM access — Gemini via the same GCP project

- No change to *which* API is used — same Generative Language API
  (`generativelanguage.googleapis.com`) already in use, which already lives
  under a GCP project. What changes is *where the key lives*: instead of a
  local `.env` file, the key is stored in **Secret Manager** and injected
  into the Cloud Run service as an environment variable at deploy time (`--
  set-secrets`), never committed to the repo or exposed to the frontend.
- The free-tier gotchas already learned (model name churn, RPM vs. daily
  quota caps — see `PROGRESS.md`) still apply; `rate_limit.py`'s throttle
  stays in the backend.

### 3. Frontend — static site on GitHub Pages

- Plain HTML/CSS/JS (no build step required, or a minimal Vite build if
  preferred) — recreates the Gradio UI's core interaction:
  - Textarea for the project description, an "Advanced settings" section
    (model, max revisions), a "Run pipeline" button.
  - On submit, opens an `EventSource` (or `fetch` with a readable stream) to
    the Cloud Run `/run` endpoint and appends each streamed event to a log
    panel live, exactly like the current Gradio log.
  - Renders the final job descriptions once the stream completes.
- Lives in a `frontend/` (or `docs/`) folder in this repo; deployed via
  **GitHub Actions** (or GitHub's built-in Pages-from-branch) on push to
  `main`.
- The only thing it talks to over the network is the Cloud Run URL — no
  secrets of any kind live in this static bundle.

### 4. CI/CD

- **Backend**: a `cloudbuild.yaml` (or a simple `gcloud run deploy --source .`
  from the backend folder) rebuilds the container and redeploys to Cloud Run
  on push — triggered via Cloud Build's GitHub trigger, so GCP is still the
  only thing executing the deploy, GitHub is just the source trigger.
- **Frontend**: a GitHub Actions workflow publishes `frontend/` to the
  `gh-pages` branch (or GitHub Pages' native "deploy from branch" if no
  build step is needed).

## Step-by-step build plan

1. **Backend**
   - Add `backend/` with a FastAPI app wrapping `jd_agents.graph.build_graph`
     and streaming `graph.stream(..., stream_mode="updates")` as SSE events
     (same diffing approach already written in `jd_agents/ui.py` — reuse that
     logic, just emit over HTTP instead of yielding to Gradio).
   - Add `backend/Dockerfile` (slim Python base image, installs `jd_agents`
     + FastAPI + Uvicorn).
   - Add `backend/requirements.txt` or reuse `pyproject.toml`.
2. **GCP project setup**
   - Reuse the existing GCP project (or a clean one) that already has the
     Generative Language API enabled.
   - Enable: Cloud Run API, Artifact Registry API, Secret Manager API, Cloud
     Build API.
   - Store the Gemini API key: `gcloud secrets create gemini-api-key
     --data-file=-`.
   - Build & deploy: `gcloud run deploy jd-agents-api --source backend/
     --region <region> --set-secrets GOOGLE_API_KEY=gemini-api-key:latest
     --allow-unauthenticated`.
   - Note the resulting Cloud Run URL.
3. **Frontend**
   - Add `frontend/index.html` (+ `app.js`, `style.css`) pointing at the
     Cloud Run URL from step 2.
   - Enable GitHub Pages on the repo (Settings → Pages → deploy from
     `frontend/` or a `gh-pages` branch via Actions).
4. **Wire CORS**
   - Set the FastAPI app's allowed origin to the actual
     `https://<username>.github.io` URL once Pages is live; redeploy backend.
5. **Smoke test**
   - Open the GitHub Pages URL, run the farmer/wearable examples again, and
     confirm the live-streaming log and final output match what the local
     Gradio UI produced.
6. **(Later)** Stress-test the review→revise loop (still unverified per
   `PROGRESS.md`), then plan the AutoHire integration point.

## What stays the same vs. what's new

| Keeps | Changes |
|---|---|
| `jd_agents/models.py`, `state.py`, `graph.py`, `rate_limit.py`, `agents/*` | `jd_agents/ui.py` (Gradio) is replaced by `backend/` (FastAPI) + `frontend/` (static) |
| Gemini Generative Language API, same GCP project | Key moves from local `.env` to GCP Secret Manager |
| CLI (`jd-agents`) can stay as a local dev/debug tool | New: Cloud Run deployment, GitHub Pages deployment, CI/CD for both |

## Cost expectations

- **Cloud Run**: free tier covers this workload comfortably at low traffic
  (scales to zero between runs, no cost while idle).
- **Gemini free tier**: same per-day/per-minute caps already hit during local
  testing — once this is "live" rather than occasional testing, revisit
  enabling billing on the Gemini API for headroom (cheap per request), as
  already flagged in `PROGRESS.md`.
- **GitHub Pages**: free for public repos.
