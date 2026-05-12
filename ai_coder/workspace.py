from __future__ import annotations

import fnmatch
import hashlib
import os
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path


DEFAULT_IGNORE_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".turbo",
}

DEFAULT_IGNORE_GLOBS = {
    "*.pyc",
    "*.pyo",
    "*.so",
    "*.dll",
    "*.dylib",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.webp",
    "*.pdf",
    "*.zip",
    "*.tar",
    "*.gz",
    "*.sqlite",
    "*.db",
}


@dataclass(frozen=True)
class CommandResult:
    command: str
    return_code: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.return_code == 0 and not self.timed_out

    def to_text(self, max_chars: int = 40_000) -> str:
        text = (
            f"COMMAND: {self.command}\n"
            f"RETURN_CODE: {self.return_code}\n"
            f"TIMED_OUT: {self.timed_out}\n\n"
            f"STDOUT:\n{self.stdout}\n\n"
            f"STDERR:\n{self.stderr}\n"
        )
        if len(text) > max_chars:
            half = max_chars // 2
            text = text[:half] + "\n...[output truncated]...\n" + text[-half:]
        return text


class Workspace:
    """A safe-ish local workspace wrapper for file and command tools.

    This class prevents path traversal, ignores common dependency/build folders,
    and only runs commands whose executable name is explicitly allowed.
    It is still code execution, so run it in a disposable repo/container for untrusted tasks.
    """

    def __init__(
        self,
        root: Path,
        allowed_commands: tuple[str, ...] = ("python", "python3", "pytest"),
        timeout_seconds: int = 90,
        max_read_bytes: int = 200_000,
        max_tool_output_chars: int = 40_000,
    ) -> None:
        self.root = root.expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.allowed_commands = tuple(allowed_commands)
        self.timeout_seconds = timeout_seconds
        self.max_read_bytes = max_read_bytes
        self.max_tool_output_chars = max_tool_output_chars

    def safe_path(self, relative_path: str) -> Path:
        if not relative_path or relative_path.strip() in {".", "./"}:
            return self.root
        candidate = (self.root / relative_path).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise ValueError(f"Path escapes workspace: {relative_path}") from exc
        return candidate

    def relpath(self, path: Path) -> str:
        return path.resolve().relative_to(self.root).as_posix()

    def is_ignored(self, path: Path) -> bool:
        rel = self.relpath(path) if path != self.root else ""
        parts = set(Path(rel).parts)
        if parts & DEFAULT_IGNORE_NAMES:
            return True
        name = path.name
        return any(fnmatch.fnmatch(name, pattern) for pattern in DEFAULT_IGNORE_GLOBS)

    def list_files(self, max_files: int = 200) -> str:
        files: list[str] = []
        for path in sorted(self.root.rglob("*")):
            if self.is_ignored(path):
                if path.is_dir():
                    # rglob cannot be pruned directly; ignored descendants will be filtered too.
                    continue
                continue
            if path.is_file():
                files.append(self.relpath(path))
            if len(files) >= max_files:
                break
        if not files:
            return "No files found in workspace."
        suffix = "" if len(files) < max_files else f"\n... showing first {max_files} files only"
        return "\n".join(files) + suffix

    def read_file(self, relative_path: str) -> str:
        path = self.safe_path(relative_path)
        if not path.exists():
            return f"ERROR: file does not exist: {relative_path}"
        if not path.is_file():
            return f"ERROR: not a file: {relative_path}"
        if self.is_ignored(path):
            return f"ERROR: ignored file type or path: {relative_path}"
        data = path.read_bytes()
        truncated = False
        if len(data) > self.max_read_bytes:
            data = data[: self.max_read_bytes]
            truncated = True
        if b"\x00" in data:
            return f"ERROR: binary file not shown: {relative_path}"
        text = data.decode("utf-8", errors="replace")
        if truncated:
            text += f"\n\n...[truncated at {self.max_read_bytes} bytes]..."
        return text

    def write_file(self, relative_path: str, content: str) -> str:
        path = self.safe_path(relative_path)
        if self.is_ignored(path):
            return f"ERROR: refusing to write ignored file type or path: {relative_path}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"OK: wrote {relative_path} ({len(content.encode('utf-8'))} bytes)"

    def run_command(self, command: str) -> CommandResult:
        command = command.strip()
        if not command:
            return CommandResult(command, 2, "", "Empty command")

        try:
            argv = shlex.split(command)
        except ValueError as exc:
            return CommandResult(command, 2, "", f"Invalid command syntax: {exc}")

        if not argv:
            return CommandResult(command, 2, "", "Empty command")

        executable = Path(argv[0]).name
        if executable not in self.allowed_commands:
            allowed = ", ".join(self.allowed_commands)
            return CommandResult(
                command,
                126,
                "",
                f"Command not allowed: {executable}. Allowed executables: {allowed}",
            )

        env = os.environ.copy()
        env.setdefault("PYTHONUNBUFFERED", "1")
        env.setdefault("PYTHONDONTWRITEBYTECODE", "1")

        try:
            completed = subprocess.run(
                argv,
                cwd=str(self.root),
                text=True,
                capture_output=True,
                timeout=self.timeout_seconds,
                env=env,
                check=False,
            )
            return CommandResult(command, completed.returncode, completed.stdout, completed.stderr)
        except subprocess.TimeoutExpired as exc:
            return CommandResult(
                command,
                124,
                exc.stdout or "",
                exc.stderr or f"Timed out after {self.timeout_seconds}s",
                timed_out=True,
            )
        except OSError as exc:
            return CommandResult(command, 127, "", f"Failed to run command: {exc}")

    def snapshot(self) -> dict[str, str]:
        snap: dict[str, str] = {}
        for path in sorted(self.root.rglob("*")):
            if path.is_file() and not self.is_ignored(path):
                try:
                    data = path.read_bytes()
                except OSError:
                    continue
                snap[self.relpath(path)] = hashlib.sha256(data).hexdigest()
        return snap

    def changed_since(self, snapshot: dict[str, str]) -> list[str]:
        current = self.snapshot()
        changed = sorted(path for path, digest in current.items() if snapshot.get(path) != digest)
        deleted = sorted(path for path in snapshot if path not in current)
        return changed + [f"DELETED: {path}" for path in deleted]
