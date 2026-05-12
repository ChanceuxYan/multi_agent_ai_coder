from __future__ import annotations

import argparse
import asyncio
import os
import sys

from dotenv import load_dotenv

from .agents import build_agent_team
from .config import Settings
from .tools import set_workspace
from .workflow import run_coding_workflow
from .workspace import Workspace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Multi-agent AI coding automation system")
    parser.add_argument("--workspace", default=".", help="Target project directory. Defaults to current directory.")
    parser.add_argument("--task", required=True, help="Coding task for the agent team.")
    parser.add_argument("--model", default=os.getenv("MODEL", "gpt-5.5"), help="Model name, e.g. gpt-5.5")
    parser.add_argument("--max-iterations", type=int, default=int(os.getenv("MAX_ITERATIONS", "3")))
    parser.add_argument("--test-command", default=os.getenv("TEST_COMMAND", "python -m pytest -q"))
    parser.add_argument("--no-tests", action="store_true", help="Skip local test command execution.")
    parser.add_argument("--timeout", type=int, default=90, help="Command timeout in seconds.")
    parser.add_argument(
        "--allow-command",
        action="append",
        default=[],
        help="Extra executable allowed for workspace commands. Example: --allow-command npm",
    )
    return parser


async def async_main() -> int:
    load_dotenv()
    args = build_parser().parse_args()
    settings = Settings.from_args(args)

    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY is not set. Copy .env.example to .env and fill it in.", file=sys.stderr)
        return 2

    workspace = Workspace(
        root=settings.workspace,
        allowed_commands=settings.allowed_commands,
        timeout_seconds=settings.timeout_seconds,
    )
    set_workspace(workspace)
    team = build_agent_team(settings.model)

    print("Multi-Agent AI Coding System")
    print(f"Workspace: {workspace.root}")
    print(f"Model: {settings.model}")
    print(f"Max iterations: {settings.max_iterations}")
    print(f"Test command: {settings.test_command or 'SKIPPED'}")
    print(f"Allowed commands: {', '.join(settings.allowed_commands)}")

    await run_coding_workflow(settings=settings, workspace=workspace, team=team)
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(async_main()))


if __name__ == "__main__":
    main()
