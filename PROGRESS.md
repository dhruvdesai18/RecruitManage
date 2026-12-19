# JD Agents — Progress Notes

Context for picking this back up. Last updated: 2026-09-28.

## The idea

A multi-agent system that writes job descriptions starting from the
**project** rather than a job title, so recruiters who aren't domain experts
can still produce precise, project-specific postings. Full spec (problem,
solution, example) was given by the user at the start of this project — see
git history / original conversation if the exact wording is needed again.
Standalone for now; the plan is to inject this into **AutoHire** once it's
proven out.

## Pipeline (implemented, working)

1. **Team Planning Agent** — reads the project description, decides which
   roles are needed and how many of each.
2. **Role Requirements Agent** — per role, works out responsibilities/skills
   specific to *this* project.
3. **Job Description Writer Agent** — turns requirements into a structured JD.
4. **Review Agent** — checks for vague language, unrealistic requirements,
   missing skills, jargon; sends back to the writer with concrete revision
   instructions if needed (loops up to `--max-revisions`, default 2).

Implemented as a LangGraph `StateGraph`:
`plan_team → requirements → write → review → (revise: back to write | advance: next role or END)`

## Stack decisions made

- **Language**: Python
- **Orchestration**: LangGraph
- **LLM provider**: Google Gemini (free tier), via `langchain-google-genai`
  — chosen over Anthropic specifically to use free-tier quota for now
- **Interfaces**: CLI (`jd-agents`) + Gradio UI (`jd-agents-ui`)

## Repo layout

```
jd_agents/
  models.py         Pydantic schemas: RoleSpec, RoleRequirements, JobDescription, ReviewFeedback, RoleWorkItem
  state.py          LangGraph GraphState (TypedDict) + initial_state()
  graph.py          LangGraph wiring + node functions + RateLimiter wiring
  rate_limit.py     Simple client-side throttle (min interval between calls)
  formatting.py     Plain-text rendering of a JobDescription for the CLI
  cli.py            `jd-agents` entry point
  ui.py             `jd-agents-ui` Gradio entry point (streams live agent progress)
  agents/
    team_planner.py
    role_requirements.py
    jd_writer.py
    reviewer.py
tests/              (empty so far — no automated tests written yet)
.env.example        GOOGLE_API_KEY=
README.md           setup + usage instructions
```

Installed in a local venv: `.venv/`, package installed editable (`pip install -e .`).

## What's been verified

- Full pipeline runs end-to-end via CLI and via the Gradio UI, confirmed on
  two real examples:
  1. Farmer crop-disease detection app → Computer Vision Engineer, Mobile App
     Developer, Back-End Developer, Agronomist. All approved.
  2. Elderly vitals-monitoring wearable → Embedded Systems Engineer (x2),
     Mobile Application Developer (x2), Backend Developer (x2), UI/UX
     Designer, Healthcare Compliance Specialist. All approved on draft #1.
- Output quality is good: project-specific tech stacks, no generic filler,
  sensible additional roles the user's own example didn't call out (e.g.
  Healthcare Compliance Specialist for a HIPAA-relevant wearable).
- Gradio UI streams each agent's stage live (`stream_mode="updates"` on the
  compiled graph, diffed against a locally tracked state dict) and renders
  final job descriptions as Markdown at the end.

## Known gap — NOT yet verified

**The review→revise loop has never actually fired.** Every role in every test
run so far was `APPROVED` on draft #1. We don't yet know if the Review Agent
would actually catch and reject a bad draft, or if it's effectively a
rubber stamp. **Next step**: deliberately feed a vaguer/more generic project
description likely to produce a flawed first draft (buzzwords, inflated
experience requirements, missing an obvious skill) and confirm:
- the reviewer sets `approved: false` with real `issues` and
  `revision_instructions`
- the writer actually revises based on that feedback
- the loop terminates correctly at `max_revisions`

## Gemini free-tier gotchas learned the hard way

- Model names churn fast — `gemini-2.0-flash` was retired mid-session,
  `gemini-3.0-flash` doesn't exist, `gemini-2.5-flash` is "no longer available
  to new users" on a fresh project. **Use `gemini-flash-latest` or
  `gemini-flash-lite-latest`** (aliases that always point to a current model)
  rather than hardcoding a version.
- Free tier has **two separate caps**: a per-minute RPM limit (~5/min for
  full flash models) and a much stricter **per-day** limit
  (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`, as low as 20
  requests/day for `gemini-3.8-flash` on a fresh project). The per-day cap is
  the one that actually blocks iteration — burned through it during testing.
  Switching `--model` to a lite variant uses a separate quota bucket.
- The AI Studio "Rate Limit" dashboard page shows a **28-day peak**, not a
  live counter — it will not visually "reset"; don't wait on it.
- A GCP project with a billing account attached uses **prepaid credits**
  instead of the free tier — if those run dry you get `402
  RESOURCE_EXHAUSTED`, not a free-tier rate-limit error. Fix: create the API
  key via "Create API key in new project" at aistudio.google.com/apikey to
  get a project with no billing attached.
- Added `jd_agents/rate_limit.py` (`RateLimiter`, min-interval throttle) and
  wired it into every LLM call in `graph.py` to self-pace under ~4 req/min by
  default (`--requests-per-minute` CLI flag / `requests_per_minute` param on
  `build_graph`). This avoids the RPM cap but does **not** help with the
  per-day cap.

## Open threads / next steps (in rough priority order)

1. Stress-test the review→revise loop (see "Known gap" above) — this is the
   most important unverified piece of the original spec.
2. Decide the longer-term LLM strategy: current free tier (20 req/day on
   flagship flash models) is too tight for real iteration. Options discussed:
   enable billing on the Gemini project (cheap per request), or switch to
   Groq's free tier (more generous, was the runner-up choice originally).
3. Gradio UI polish: was about to add one-click example project descriptions
   (`gr.Examples`) tied to the project description textbox — edit was
   proposed but not applied (user paused it to show a working test result
   instead). Revisit if still wanted.
4. No automated tests exist yet (`tests/` is empty). Consider adding at least
   a test that mocks the LLM and checks the graph's routing logic
   (revise-until-approved-or-max, advance-through-roles) independent of any
   real API calls.
5. Eventually: figure out the actual integration point into AutoHire (not
   scoped yet — AutoHire's structure/stack hasn't been discussed in this
   project at all so far).

## How to resume

```bash
cd /Users/dhruvdesai/Downloads/RecruitManage
source .venv/bin/activate
jd-agents-ui   # or: jd-agents --project "..."
```

`.env` must have a working `GOOGLE_API_KEY` (see gotchas above if it's
throwing quota/auth errors).
