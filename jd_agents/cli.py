"""CLI entry point: describe a project, get back reviewed job descriptions."""

from __future__ import annotations

import json
from pathlib import Path

import click
from dotenv import load_dotenv

from .formatting import render_job_description
from .graph import build_graph
from .state import initial_state


@click.command()
@click.option(
    "--project",
    "-p",
    prompt="Describe the project",
    help="Plain-language description of the project and its goal.",
)
@click.option(
    "--max-revisions",
    default=2,
    show_default=True,
    help="Max review-driven rewrites allowed per role before it is finalized anyway.",
)
@click.option(
    "--model",
    default="gemini-flash-latest",
    show_default=True,
    help="Google Gemini model to use for every agent in the pipeline.",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(dir_okay=False, writable=True, path_type=Path),
    default=None,
    help="Optional path to also write the results as JSON.",
)
@click.option(
    "--requests-per-minute",
    default=4,
    show_default=True,
    help="Client-side throttle to stay under the model's free-tier rate limit.",
)
def main(
    project: str, max_revisions: int, model: str, output: Path | None, requests_per_minute: float
) -> None:
    load_dotenv()

    graph = build_graph(model_name=model, requests_per_minute=requests_per_minute)
    result = graph.invoke(initial_state(project, max_revisions=max_revisions))

    job_descriptions = result["final_job_descriptions"]
    if not job_descriptions:
        click.echo("No roles were identified for this project.")
        return

    for index, jd in enumerate(job_descriptions):
        if index > 0:
            click.echo("\n" + "=" * 60 + "\n")
        click.echo(render_job_description(jd))

    if output is not None:
        output.write_text(json.dumps([jd.model_dump() for jd in job_descriptions], indent=2))
        click.echo(f"\nSaved JSON to {output}")


if __name__ == "__main__":
    main()
