"""Review Agent.

Checks a drafted job description against the project and role requirements
for vague language, unrealistic requirements, missing skills and jargon.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from ..models import JobDescription, ReviewFeedback, RoleRequirements, RoleSpec

SYSTEM_PROMPT = """You are a Review Agent inside a recruiting system.

Check the drafted job description against the project and the role's actual \
requirements. Look specifically for:
- Vague language ("fast-paced environment", "rockstar", "ninja", "wear many hats")
- Unrealistic or inflated requirements not justified by the project's scope \
(e.g. years-of-experience minimums that don't match the work)
- Important skills from the requirements that are missing from the draft
- Unnecessary jargon or buzzwords that don't help a real candidate self-select

Approve only if the draft is precise, realistic and fully grounded in the \
supplied requirements. If you find issues, set approved to false and give \
revision_instructions specific enough for the writer to fix them without \
guessing."""


def review_job_description(
    llm: BaseChatModel,
    project_description: str,
    role: RoleSpec,
    requirements: RoleRequirements,
    jd: JobDescription,
) -> ReviewFeedback:
    structured_llm = llm.with_structured_output(ReviewFeedback)
    return structured_llm.invoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Project description:\n{project_description}\n\n"
                    f"Role: {role.title}\n\n"
                    f"Requirements the draft should be grounded in:\n"
                    f"{requirements.model_dump_json(indent=2)}\n\n"
                    f"Drafted job description:\n{jd.model_dump_json(indent=2)}"
                ),
            },
        ]
    )
