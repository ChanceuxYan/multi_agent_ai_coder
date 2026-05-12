from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the multi-agent coding workflow."""

    workspace: Path
    task: str
    model: str
    max_iterations: int
    test_command: str | None
    timeout_seconds: int
    allowed_commands: tuple[str, ...]

    @staticmethod
    def from_args(args) -> "Settings":
        default_allowed = ("python", "python3", "pytest")
        extra_allowed = tuple(args.allow_command or ())
        allowed = tuple(dict.fromkeys([*default_allowed, *extra_allowed]))

        test_command = None if args.no_tests else (args.test_command or os.getenv("TEST_COMMAND") or "python -m pytest -q")

        return Settings(
            workspace=Path(args.workspace).expanduser().resolve(),
            task=args.task,
            model=args.model or os.getenv("MODEL", "gpt-5.5"),
            max_iterations=args.max_iterations or int(os.getenv("MAX_ITERATIONS", "3")),
            test_command=test_command,
            timeout_seconds=args.timeout,
            allowed_commands=allowed,
        )
