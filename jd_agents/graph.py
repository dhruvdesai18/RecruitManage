"""LangGraph wiring for the job-description pipeline.

Flow:
    plan_team -> requirements -> write -> review -> (loop back to write on
    rejection, up to max_revisions) -> advance to next role -> requirements
    ... until every role has a finalized job description.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from .agents.jd_writer import write_job_description
from .agents.reviewer import review_job_description
from .agents.role_requirements import define_requirements
from .agents.team_planner import plan_team
from .models import RoleWorkItem
from .rate_limit import RateLimiter
from .state import GraphState


def _plan_team_node(llm: BaseChatModel, rate_limiter: RateLimiter):
    def node(state: GraphState) -> GraphState:
        rate_limiter.wait()
        team_plan = plan_team(llm, state["project_description"])
        return {
            "roles": team_plan.roles,
            "work_items": [RoleWorkItem(role=role) for role in team_plan.roles],
            "current_index": 0,
        }

    return node


def _requirements_node(llm: BaseChatModel, rate_limiter: RateLimiter):
    def node(state: GraphState) -> GraphState:
        work_items = state["work_items"]
        index = state["current_index"]
        item = work_items[index]
        rate_limiter.wait()
        item.requirements = define_requirements(llm, state["project_description"], item.role)
        return {"work_items": work_items}

    return node


def _write_node(llm: BaseChatModel, rate_limiter: RateLimiter):
    def node(state: GraphState) -> GraphState:
        work_items = state["work_items"]
        index = state["current_index"]
        item = work_items[index]

        last_feedback = item.review_history[-1] if item.review_history else None
        revision_instructions = last_feedback.revision_instructions if last_feedback else None

        rate_limiter.wait()
        item.jd = write_job_description(
            llm,
            state["project_description"],
            item.role,
            item.requirements,
            previous_draft=item.jd,
            revision_instructions=revision_instructions,
        )
        return {"work_items": work_items}

    return node


def _review_node(llm: BaseChatModel, rate_limiter: RateLimiter):
    def node(state: GraphState) -> GraphState:
        work_items = state["work_items"]
        index = state["current_index"]
        item = work_items[index]

        rate_limiter.wait()
        feedback = review_job_description(
            llm, state["project_description"], item.role, item.requirements, item.jd
        )
        item.review_history.append(feedback)
        if not feedback.approved:
            item.revision_count += 1
        return {"work_items": work_items}

    return node


def _route_after_review(state: GraphState) -> str:
    item = state["work_items"][state["current_index"]]
    last_feedback = item.review_history[-1]
    if last_feedback.approved or item.revision_count >= state["max_revisions"]:
        return "advance"
    return "revise"


def _advance_node(state: GraphState) -> GraphState:
    index = state["current_index"]
    item = state["work_items"][index]
    final_job_descriptions = list(state["final_job_descriptions"])
    final_job_descriptions.append(item.jd)
    return {
        "final_job_descriptions": final_job_descriptions,
        "current_index": index + 1,
    }


def _route_after_advance(state: GraphState) -> str:
    if state["current_index"] < len(state["work_items"]):
        return "next_role"
    return "done"


def _route_after_plan(state: GraphState) -> str:
    if state["work_items"]:
        return "has_roles"
    return "no_roles"


def build_graph(
    model_name: str = "gemini-flash-latest",
    temperature: float = 0.3,
    requests_per_minute: float = 4,
) -> CompiledStateGraph:
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=temperature, max_retries=6)
    rate_limiter = RateLimiter(min_interval_seconds=60.0 / requests_per_minute)

    graph = StateGraph(GraphState)
    graph.add_node("plan_team", _plan_team_node(llm, rate_limiter))
    graph.add_node("requirements", _requirements_node(llm, rate_limiter))
    graph.add_node("write", _write_node(llm, rate_limiter))
    graph.add_node("review", _review_node(llm, rate_limiter))
    graph.add_node("advance", _advance_node)

    graph.set_entry_point("plan_team")
    graph.add_conditional_edges("plan_team", _route_after_plan, {"has_roles": "requirements", "no_roles": END})
    graph.add_edge("requirements", "write")
    graph.add_edge("write", "review")
    graph.add_conditional_edges("review", _route_after_review, {"revise": "write", "advance": "advance"})
    graph.add_conditional_edges("advance", _route_after_advance, {"next_role": "requirements", "done": END})

    return graph.compile()
