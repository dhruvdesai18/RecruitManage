
<div align="center">

# RecruitManage

**Multi-Agent Workforce Planning & Job Description Generation**

An agentic AI system that transforms natural language project requirements into structured workforce plans and project-specific job descriptions through collaborative reasoning and iterative feedback.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langchain&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-886FBF?style=flat-square&logo=googlegemini&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white)
![Gradio](https://img.shields.io/badge/Gradio-FF7C00?style=flat-square&logo=gradio&logoColor=white)

[AutoHire Integration](https://github.com/dhruvdesai18/AutoHire)

</div>

---

## Overview

Traditional job descriptions start with a predefined role.

RecruitManage starts with the **project itself**, identifying the workforce required, determining role-specific responsibilities and generating reviewed job descriptions through a coordinated multi-agent pipeline.

## Key Features

- Automated workforce and team planning.
- Project-specific role and skill identification.
- Multi-agent orchestration using LangGraph.
- Iterative generation, review and refinement.
- Real-time execution through an interactive Gradio interface.
- CLI support and structured JSON output.

## Agent Architecture

```mermaid
flowchart TD
    A[Project Description] --> B[Team Planning Agent]
    B --> C[Role Requirements Agent]
    C --> D[Job Description Writer]
    D --> E[Review Agent]
    E --> F{Approved or Limit Reached?}
    F -->|No - Revise| D
    F -->|Yes| G[Final Job Description]
    G --> H[Structured Output]
```

The requirements, writing and review stages execute independently for each identified role.

## Multi-Agent System

| Agent | Responsibility |
| :--- | :--- |
| Team Planner | Identifies required roles and team composition |
| Role Requirements | Determines project-specific responsibilities and skills |
| JD Writer | Generates structured job descriptions |
| Reviewer | Identifies inconsistencies, vague language and unrealistic requirements |

The writer and reviewer operate within an iterative feedback loop until the description is approved or the configured revision limit is reached.

## Technology Stack

| Component | Technology |
| :--- | :--- |
| Programming Language | Python |
| Agent Orchestration | LangGraph |
| Language Model | Google Gemini |
| Structured Data | Pydantic |
| User Interface | Gradio |
| Output | CLI, JSON |

## Quick Start

```bash
git clone https://github.com/dhruvdesai18/RecruitManage.git
cd RecruitManage

python -m venv .venv
source .venv/bin/activate

pip install -e .
cp .env.example .env
```

Obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) and configure `GOOGLE_API_KEY` in your `.env` file.

### Interactive Interface

```bash
jd-agents-ui
```

Launch the Gradio interface to observe agent execution, role planning and iterative job description generation in real time.

### Command Line

```bash
jd-agents --project "Build an AI-powered healthcare analytics platform."
```

<details>
<summary><b>CLI Configuration</b></summary>

<br>

| Argument | Default | Description |
| :--- | :--- | :--- |
| `--project` | Required | Natural language project description |
| `--max-revisions` | `2` | Maximum revision cycles |
| `--model` | `gemini-flash-latest` | Gemini model |
| `--requests-per-minute` | `4` | Client-side rate limit |
| `--output` | Optional | JSON output file |

Example:

```bash
jd-agents \
  --project "Build an AI-powered recruitment platform" \
  --max-revisions 3 \
  --output result.json
```

Alternatively, run without installing the CLI:

```bash
python -m jd_agents.cli --project "Your project description"
```

</details>

<details>
<summary><b>Project Structure</b></summary>

<br>

```text
RecruitManage/
├── jd_agents/
│   ├── agents/
│   │   ├── team_planner.py
│   │   ├── role_requirements.py
│   │   ├── jd_writer.py
│   │   └── reviewer.py
│   ├── models.py
│   ├── state.py
│   ├── graph.py
│   ├── rate_limit.py
│   ├── formatting.py
│   ├── cli.py
│   └── ui.py
└── .env.example
```

</details>

<details>
<summary><b>API & Rate Limits</b></summary>

<br>

RecruitManage includes client-side request throttling to accommodate Gemini API rate limits.

API quotas vary depending on the selected model and account tier. If a quota is exceeded, switch to another supported model or wait for the quota to reset.

</details>

## Integration with AutoHire

RecruitManage was originally developed as a standalone LangGraph prototype.

Its multi-agent architecture was subsequently integrated into [**AutoHire**](https://github.com/dhruvdesai18/AutoHire), an end-to-end AI recruitment platform, through a lightweight Python reimplementation with real-time browser streaming.

This repository preserves the original LangGraph implementation as an independently runnable system.

---

<div align="center">

Developed by **[Dhruv Atul Desai](https://github.com/dhruvdesai18)**

[Portfolio](https://dhruvdesai18.github.io/myportfolio/) · [LinkedIn](https://www.linkedin.com/in/dhruvatuldesai18/) · [GitHub](https://github.com/dhruvdesai18)

</div>
