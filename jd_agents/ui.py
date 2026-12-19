"""Gradio UI: describe a project, watch each agent work through every role live."""

from __future__ import annotations

from typing import Iterator, Tuple

import gradio as gr
from dotenv import load_dotenv

from .graph import build_graph
from .models import JobDescription
from .state import initial_state

load_dotenv()


def _render_final_markdown(job_descriptions: list[JobDescription]) -> str:
    if not job_descriptions:
        return "_No roles were identified for this project._"

    sections = []
    for jd in job_descriptions:
        section = [f"## {jd.title}", "", f"**About the role:** {jd.about_the_role}", ""]
        section.append("**Responsibilities:**")
        section += [f"- {item}" for item in jd.responsibilities]
        section.append("")
        section.append("**Required skills:**")
        section += [f"- {item}" for item in jd.required_skills]
        section.append("")
        section.append("**Preferred skills:**")
        section += [f"- {item}" for item in jd.preferred_skills]
        sections.append("\n".join(section))

    return "\n\n---\n\n".join(sections)


def run_pipeline(
    project_description: str,
    max_revisions: int,
    model: str,
    requests_per_minute: int,
) -> Iterator[Tuple[str, str]]:
    if not project_description.strip():
        yield "Please describe a project first.", ""
        return

    log_lines: list[str] = ["### Starting pipeline...", ""]
    yield "\n".join(log_lines), ""

    graph = build_graph(model_name=model, requests_per_minute=requests_per_minute)
    state = initial_state(project_description, max_revisions=max_revisions)
    current_state = dict(state)

    try:
        for update in graph.stream(state, stream_mode="updates"):
            for node_name, delta in update.items():
                current_state.update(delta)
                index = current_state.get("current_index", 0)
                work_items = current_state.get("work_items", [])

                if node_name == "plan_team":
                    roles = current_state["roles"]
                    log_lines.append(f"### Team Planning Agent")
                    log_lines.append(f"Identified {len(roles)} role(s) needed for this project:")
                    for role in roles:
                        log_lines.append(f"- **{role.count}x {role.title}** — {role.rationale}")
                    log_lines.append("")

                elif node_name == "requirements" and index < len(work_items):
                    item = work_items[index]
                    log_lines.append(f"### Role Requirements Agent — {item.role.title}")
                    log_lines.append(f"What they'll build: {item.requirements.what_they_will_build}")
                    log_lines.append("")

                elif node_name == "write" and index < len(work_items):
                    item = work_items[index]
                    attempt = item.revision_count + 1
                    log_lines.append(
                        f"### Job Description Writer Agent — {item.role.title} (draft #{attempt})"
                    )
                    log_lines.append("")

                elif node_name == "review" and index < len(work_items):
                    item = work_items[index]
                    feedback = item.review_history[-1]
                    status = "APPROVED" if feedback.approved else "NEEDS REVISION"
                    log_lines.append(f"### Review Agent — {item.role.title}: {status}")
                    if not feedback.approved:
                        for issue in feedback.issues:
                            log_lines.append(f"- issue: {issue}")
                        if feedback.revision_instructions:
                            log_lines.append(f"- instructions to writer: {feedback.revision_instructions}")
                    log_lines.append("")

                elif node_name == "advance":
                    finals = current_state["final_job_descriptions"]
                    log_lines.append(f"### Finalized: {finals[-1].title}")
                    log_lines.append("")

                yield "\n".join(log_lines), ""

    except Exception as exc:  # surface pipeline/API errors in the UI instead of a blank crash
        log_lines.append(f"### Error\n```\n{exc}\n```")
        yield "\n".join(log_lines), ""
        return

    log_lines.append("### Done")
    final_markdown = _render_final_markdown(current_state.get("final_job_descriptions", []))
    yield "\n".join(log_lines), final_markdown


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="JD Agents") as demo:
        gr.Markdown(
            "# Job Description Multi-Agent Pipeline\n"
            "Describe a project in plain language. Watch the team-planning, "
            "requirements, writing and review agents work through each role live."
        )
        project_input = gr.Textbox(
            label="Project description",
            lines=4,
            placeholder=(
                "We want to build an app where farmers photograph their crops "
                "and get disease detection and treatment advice."
            ),
        )

        with gr.Accordion("Advanced settings", open=False):
            model_input = gr.Textbox(label="Gemini model", value="gemini-flash-lite-latest")
            max_revisions_input = gr.Slider(
                0, 5, value=2, step=1, label="Max review revisions per role"
            )
            rpm_input = gr.Slider(1, 10, value=4, step=1, label="Requests per minute (throttle)")

        run_button = gr.Button("Run pipeline", variant="primary")

        log_output = gr.Markdown(label="Pipeline log")
        result_output = gr.Markdown(label="Final job descriptions")

        run_button.click(
            fn=run_pipeline,
            inputs=[project_input, max_revisions_input, model_input, rpm_input],
            outputs=[log_output, result_output],
        )

    return demo


def main() -> None:
    build_ui().launch()


if __name__ == "__main__":
    main()
