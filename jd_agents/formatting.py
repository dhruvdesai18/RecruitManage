"""Plain-text rendering of a JobDescription for terminal output."""

from __future__ import annotations

from .models import JobDescription


def render_job_description(jd: JobDescription) -> str:
    lines = [jd.title, "", "About the role:", jd.about_the_role, "", "Responsibilities:"]
    lines += [f"- {item}" for item in jd.responsibilities]
    lines += ["", "Required skills:"]
    lines += [f"- {item}" for item in jd.required_skills]
    lines += ["", "Preferred skills:"]
    lines += [f"- {item}" for item in jd.preferred_skills]
    return "\n".join(lines)
