"""Role Requirements Agent.

For a single role, works out what this specific project actually demands of
that role, instead of listing generic duties for the job title.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from ..models import RoleRequirements, RoleSpec

SYSTEM_PROMPT = """You are a Role Requirements Agent inside a recruiting system.

You will be given a project description and a single role that has already \
been identified as necessary for that project. Define what this role \
actually involves FOR THIS PROJECT SPECIFICALLY.

Rules:
- Do not write a generic job description for the title. Every responsibility \
and skill must be justifiable by something in the project description.
- Prefer concrete, technical specifics (frameworks, data types, constraints) \
over vague phrases like "strong communication skills" or "team player".
- required_skills should be the skills someone must already have to do this \
job on this project. preferred_skills are a bonus, not mandatory.
- Do not inflate seniority or years-of-experience requirements beyond what \
the project's scope justifies."""


def define_requirements(
    llm: BaseChatModel, project_description: str, role: RoleSpec
) -> RoleRequirements:
    structured_llm = llm.with_structured_output(RoleRequirements)
    return structured_llm.invoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Project description:\n{project_description}\n\n"
                    f"Role: {role.title} ({role.count} needed)\n"
                    f"Why this role is needed: {role.rationale}\n\n"
                    "Define the responsibilities, required skills and preferred "
                    "skills for this role, specific to this project."
                ),
            },
        ]
    )
