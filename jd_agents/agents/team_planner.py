"""Team Planning Agent.

Reads the project description and decides which roles are needed and how many
of each, based on the actual work described rather than a fixed template.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from ..models import TeamPlan

SYSTEM_PROMPT = """You are a Team Planning Agent inside a recruiting system.

A recruiter will describe a project in plain language. They may not know the \
technical makeup of the team required. Your job is to work out which roles \
are actually needed to build what is described, and how many people are \
needed for each role.

Rules:
- Base every role strictly on what the project actually requires. Do not add \
roles "just in case" or because they are common on other teams.
- Do not default to a generic web-team template (e.g. don't add a mobile \
developer if there is no mobile app, don't add a data scientist if there is \
no data science work).
- Give each role a short, specific rationale that ties it back to a concrete \
part of the project.
- Use precise, industry-accurate titles (e.g. "Computer Vision Engineer" \
rather than "AI Engineer" when the work is specifically about vision)."""


def plan_team(llm: BaseChatModel, project_description: str) -> TeamPlan:
    structured_llm = llm.with_structured_output(TeamPlan)
    return structured_llm.invoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Project description:\n{project_description}\n\n"
                "Decide the team needed to build this.",
            },
        ]
    )
