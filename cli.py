"""UIを起動せず、単一の意思決定熟議と成果物出力を実行するCLI"""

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
    """CLI引数のparserを構築する"""
    parser = argparse.ArgumentParser(description="根拠付きのマルチエージェント熟議をヘッドレス実行します。")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--question", help="決めたいことを直接指定します。")
    source.add_argument("--example", choices=tuple(load_examples()), help="examples内の意思決定例を指定します。")
    parser.add_argument("--context", default="", help="判断に必要な背景を指定します。")
    parser.add_argument("--context-file", type=Path, help="背景をUTF-8ファイルから読み込みます。")
    parser.add_argument("--model", help="モデルID。省略時は環境設定の既定値を使用します。")
    parser.add_argument(
        "--reasoning-effort",
        choices=tuple(OPENAI_REASONING_OPTIONS),
        default=settings.openai_reasoning_effort,
        help="OpenAI APIの内部推論強度です。",
    )
    parser.add_argument(
        "--profile",
        choices=tuple(RUN_PROFILES),
        default=settings.default_run_profile,
    )
    parser.add_argument("--output", type=Path, help="Markdownレポートの保存先です。")
    parser.add_argument("--trace", type=Path, help="JSON実行トレースの保存先です。")
    parser.add_argument("--no-web-search", action="store_true", help="Hosted Web Searchを無効にします。")
    return parser


def main(argv: list[str] | None = None) -> int:
    """引数を検証して議論を実行し、レポートを標準出力またはファイルへ書く"""
    args = build_parser().parse_args(argv)
    if error := setup_error():
        print(error, file=sys.stderr)
        return 2

    if args.context_file:
        try:
            context = args.context_file.read_text(encoding="utf-8").strip()
        except OSError as exc:
            print(f"背景ファイルを読めません: {exc}", file=sys.stderr)
            return 2
    elif args.example:
        context = load_examples()[args.example][1]
    else:
        context = args.context.strip()
    question = load_examples()[args.example][0] if args.example else args.question.strip()
    if not question:
        print("決めたいことが空です。", file=sys.stderr)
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
    # CLIはプロセス境界なので、内部例外をtracebackのまま利用者へ露出せず終了コードへ変換する
    try:
        state, messages = run_to_completion(runner, request, _print_progress)
    except Exception as exc:
        print(f"実行に失敗しました: {exc}", file=sys.stderr)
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
        print(f"成果物を書き込めません: {exc}", file=sys.stderr)
        return 1
    return 0


def _print_progress(execution: NodeExecution) -> None:
    """完了したノードと所要時間を標準エラーへ1行表示する"""
    print(
        f"[{execution.role}] round={execution.round_number} elapsed={execution.elapsed:.1f}s",
        file=sys.stderr,
    )


# import時に引数解析を走らせず、テストからmain()を直接呼べるようにする
if __name__ == "__main__":
    raise SystemExit(main())
