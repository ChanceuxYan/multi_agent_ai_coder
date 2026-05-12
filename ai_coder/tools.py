from __future__ import annotations

from agents import function_tool

from .workspace import Workspace

_WORKSPACE: Workspace | None = None


def set_workspace(workspace: Workspace) -> None:
    global _WORKSPACE
    _WORKSPACE = workspace


def get_workspace() -> Workspace:
    if _WORKSPACE is None:
        raise RuntimeError("Workspace has not been initialized")
    return _WORKSPACE


@function_tool
def list_workspace_files(max_files: int = 200) -> str:
    """List text-like files in the current coding workspace."""
    return get_workspace().list_files(max_files=max_files)


@function_tool
def read_workspace_file(path: str) -> str:
    """Read a UTF-8 text file from the workspace.

    Args:
        path: Relative path inside the workspace.
    """
    return get_workspace().read_file(path)


@function_tool
def write_workspace_file(path: str, content: str) -> str:
    """Create or replace a UTF-8 text file in the workspace.

    Args:
        path: Relative path inside the workspace.
        content: Full new file content.
    """
    return get_workspace().write_file(path, content)


@function_tool
def run_workspace_command(command: str) -> str:
    """Run an allowed command in the workspace and return stdout/stderr.

    Args:
        command: Command line to execute. The executable must be allowed by the CLI config.
    """
    return get_workspace().run_command(command).to_text()
