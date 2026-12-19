"""Pydantic schemas shared across the agent pipeline."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class RoleSpec(BaseModel):
    title: str = Field(description="Job title for this role, e.g. 'Computer Vision Engineer'")
    count: int = Field(description="Number of people needed for this role")
    rationale: str = Field(description="Why this role is needed, tied to the specific project")


class TeamPlan(BaseModel):
    roles: List[RoleSpec]


class RoleRequirements(BaseModel):
    what_they_will_build: str = Field(
        description="Concrete description of what this person will build/work on for this specific project"
    )
    responsibilities: List[str]
    required_skills: List[str]
    preferred_skills: List[str]


class JobDescription(BaseModel):
    title: str
    about_the_role: str
    responsibilities: List[str]
    required_skills: List[str]
    preferred_skills: List[str]


class ReviewFeedback(BaseModel):
    approved: bool
    issues: List[str] = Field(
        default_factory=list,
        description="Specific problems found: vague language, unrealistic requirements, missing skills, jargon",
    )
    revision_instructions: Optional[str] = Field(
        default=None, description="Concrete instructions for the writer agent to fix the job description"
    )


class RoleWorkItem(BaseModel):
    role: RoleSpec
    requirements: Optional[RoleRequirements] = None
    jd: Optional[JobDescription] = None
    revision_count: int = 0
    review_history: List[ReviewFeedback] = Field(default_factory=list)
