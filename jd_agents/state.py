"""Graph state definition for the LangGraph pipeline."""

from __future__ import annotations

from typing import List, TypedDict

from .models import JobDescription, RoleSpec, RoleWorkItem


class GraphState(TypedDict):
    project_description: str
    roles: List[RoleSpec]
    work_items: List[RoleWorkItem]
    current_index: int
    max_revisions: int
    final_job_descriptions: List[JobDescription]


def initial_state(project_description: str, max_revisions: int = 2) -> GraphState:
    return GraphState(
        project_description=project_description,
        roles=[],
        work_items=[],
        current_index=0,
        max_revisions=max_revisions,
        final_job_descriptions=[],
    )
