"""Run one deliberation and export its artifacts without starting the UI."""

import argparse
import sys
from pathlib import Path

from deliberation.config import RUN_PROFILES
from deliberation.workflow import build_graph
from llm.model_config import OPENAI_REASONING_OPTIONS
from llm.openai_client import setup_error
from services.discussion_models import NodeExecution, RunRequest
from services.discussion_runner import DiscussionRunner
from services.headless import run_to_completion
from settings import settings
from utils.decision_artifacts import build_markdown_report, build_trace_json
from utils.examples import load_examples


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Run an evidence-based discussion with multiple agents from the command line."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--question", help="Enter the decision question.")
    source.add_argument(
        "--example", choices=tuple(load_examples()), help="Choose a decision scenario from the examples directory."
    )
    parser.add_argument("--context", default="", help="Supply background for the decision.")
    parser.add_argument("--context-file", type=Path, help="Read the background from a UTF-8 file.")
    parser.add_argument("--model", help="Select a model ID. The default comes from the environment.")
    parser.add_argument(
        "--reasoning-effort",
        choices=tuple(OPENAI_REASONING_OPTIONS),
        default=settings.openai_reasoning_effort,
        help="Set the reasoning effort for the OpenAI API.",
    )
    parser.add_argument(
        "--profile",
        choices=tuple(RUN_PROFILES),
        default=settings.default_run_profile,
    )
    parser.add_argument("--output", type=Path, help="Save the Markdown report to this path.")
    parser.add_argument("--trace", type=Path, help="Save the JSON run trace to this path.")
    parser.add_argument("--no-web-search", action="store_true", help="Disable hosted web search.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Validate arguments, run the discussion and write the report to stdout or a file."""
    args = build_parser().parse_args(argv)
    if error := setup_error():
        print(error, file=sys.stderr)
        return 2

    if args.context_file:
        try:
            context = args.context_file.read_text(encoding="utf-8").strip()
        except OSError as exc:
            print(f"Could not read the background file: {exc}", file=sys.stderr)
            return 2
    elif args.example:
        context = load_examples()[args.example][1]
    else:
        context = args.context.strip()
    question = load_examples()[args.example][0] if args.example else args.question.strip()
    if not question:
        print("Enter a decision question.", file=sys.stderr)
        return 2
    request = RunRequest(
        question=question,
        context=context,
        constraints=[],
        stakeholders=[],
        run_profile=args.profile,
        model=args.model or settings.openai_model,
        reasoning_effort=args.reasoning_effort,
        web_search_enabled=not args.no_web_search,
    )
    runner = DiscussionRunner(build_graph())
    # Translate internal exceptions to exit codes so CLI users do not receive tracebacks.
    try:
        state, messages = run_to_completion(runner, request, _print_progress)
    except Exception as exc:
        print(f"The discussion failed: {exc}", file=sys.stderr)
        return 1

    report = build_markdown_report(state, messages)
    try:
        if args.output:
            args.output.write_text(report, encoding="utf-8")
        else:
            print(report)
        if args.trace:
            args.trace.write_text(build_trace_json(state, messages, []), encoding="utf-8")
    except OSError as exc:
        print(f"Could not write the output files: {exc}", file=sys.stderr)
        return 1
    return 0


def _print_progress(execution: NodeExecution) -> None:
    """Print one line per completed node with elapsed time to stderr."""
    print(
        f"[{execution.role}] round={execution.round_number} elapsed={execution.elapsed:.1f}s",
        file=sys.stderr,
    )


# Defer argument parsing until execution so tests can import and call main() directly.
if __name__ == "__main__":
    raise SystemExit(main())
