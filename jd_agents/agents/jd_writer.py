"""Job Description Writer Agent.

Turns a role's requirements into a clear, well-structured job description.
Can also revise a previous draft based on reviewer feedback.
"""

from __future__ import annotations

from typing import Optional

from langchain_core.language_models.chat_models import BaseChatModel

from ..models import JobDescription, RoleRequirements, RoleSpec

SYSTEM_PROMPT = """You are a Job Description Writer Agent inside a recruiting system.

Turn the given role requirements into a clear, well-structured job posting.

Rules:
- "about_the_role" is 1-3 sentences, written to the candidate ("You will..."), \
describing what they will actually build or work on for this project.
- responsibilities, required_skills and preferred_skills should read naturally \
as a job posting, not as a dump of the raw requirements.
- Do not add anything not supported by the given requirements.
- If revision instructions are provided, treat them as mandatory changes to \
the previous draft, not suggestions."""


def write_job_description(
    llm: BaseChatModel,
    project_description: str,
    role: RoleSpec,
    requirements: RoleRequirements,
    previous_draft: Optional[JobDescription] = None,
    revision_instructions: Optional[str] = None,
) -> JobDescription:
    structured_llm = llm.with_structured_output(JobDescription)

    user_content = (
        f"Project description:\n{project_description}\n\n"
        f"Role: {role.title}\n\n"
        f"What they will build: {requirements.what_they_will_build}\n"
        f"Responsibilities: {requirements.responsibilities}\n"
        f"Required skills: {requirements.required_skills}\n"
        f"Preferred skills: {requirements.preferred_skills}\n\n"
        "Write the job description."
    )

    if previous_draft is not None and revision_instructions:
        user_content += (
            f"\n\nPrevious draft:\n{previous_draft.model_dump_json(indent=2)}\n\n"
            f"Mandatory revision instructions from the review agent:\n{revision_instructions}"
        )

    return structured_llm.invoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
    )
