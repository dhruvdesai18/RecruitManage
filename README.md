# jd-agents

A multi-agent pipeline that writes job descriptions starting from the
**project** rather than the job title. Describe what you want to build, and
it works out the team needed and writes a precise, project-specific job
description for each role.

This started as a standalone prototype and has since been folded into
[AutoHire](https://github.com/dhruvdesai18/AutoHire), an AI-driven hiring
pipeline, as its "Describe a project" feature. AutoHire's version is a plain-
Python reimplementation of the same four agents (no LangGraph), streamed to the
browser as they run. This repo is the original LangGraph version, kept as a
runnable CLI and UI.

## How it works

1. **Team planning agent** — reads the project description and decides which
   roles are needed and how many of each.
2. **Role requirements agent** — for each role, works out the responsibilities,
   required skills and preferred skills specific to this project (not a
   generic list for the job title).
3. **Job description writer agent** — turns those requirements into a
   well-structured job description.
4. **Review agent** — checks each draft for vague language, unrealistic
   requirements, missing skills and unnecessary jargon, and sends it back to
   the writer with concrete revision instructions if needed.

Steps 2-4 run per role, with the writer/review loop repeating (up to
`--max-revisions`) until the reviewer approves or the limit is hit.

## Setup

Uses Google Gemini's free tier (get a key at https://aistudio.google.com/apikey).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env  # then fill in GOOGLE_API_KEY
```

## Usage

```bash
jd-agents --project "We want to build an app where farmers photograph their crops and get disease detection and treatment advice."
```

Or run it without installing:

```bash
python -m jd_agents.cli --project "..."
```

Options:

- `--max-revisions` (default `2`) — how many writer/review cycles a role gets
  before being finalized as-is.
- `--model` (default `gemini-flash-latest`) — Gemini model used by every agent.
- `--requests-per-minute` (default `4`) — client-side throttle to stay under
  the free tier's rate limit.
- `--output result.json` — also write the finalized job descriptions as JSON.

### UI

To watch the pipeline run live (team plan → requirements → write → review,
per role) instead of using the CLI:

```bash
jd-agents-ui
```

Opens a local Gradio page where you enter the project description and see
each agent's stage update in real time, ending with the finalized job
descriptions rendered per role.

### Free tier notes

Google's free tier caps requests per day per model (as low as 20/day on some
models) in addition to a per-minute limit. If you hit a quota error, either
switch `--model` to a lighter variant (e.g. `gemini-flash-lite-latest`) to use
a separate quota bucket, or wait for the daily reset (midnight Pacific Time).

## Project layout

```
jd_agents/
  models.py             Pydantic schemas shared across agents
  state.py               LangGraph state definition
  graph.py                LangGraph wiring (plan -> requirements -> write -> review -> loop)
  rate_limit.py          Client-side throttle to respect free-tier rate limits
  formatting.py          Plain-text rendering for the CLI
  cli.py                    CLI entry point
  ui.py                     Gradio UI entry point
  agents/
    team_planner.py
    role_requirements.py
    jd_writer.py
    reviewer.py
```
