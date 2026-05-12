from __future__ import annotations

from dataclasses import dataclass

from agents import Agent

from .prompts import (
    CODER_INSTRUCTIONS,
    PLANNER_INSTRUCTIONS,
    REVIEWER_INSTRUCTIONS,
    SUMMARIZER_INSTRUCTIONS,
    TESTER_INSTRUCTIONS,
)
from .tools import list_workspace_files, read_workspace_file, run_workspace_command, write_workspace_file


@dataclass(frozen=True)
class AgentTeam:
    planner: Agent
    coder: Agent
    reviewer: Agent
    tester: Agent
    summarizer: Agent


def build_agent_team(model: str) -> AgentTeam:
    planner = Agent(
        name="Planner Agent",
        model=model,
        instructions=PLANNER_INSTRUCTIONS,
    )

    coder = Agent(
        name="Coder Agent",
        model=model,
        instructions=CODER_INSTRUCTIONS,
        tools=[list_workspace_files, read_workspace_file, write_workspace_file],
    )

    reviewer = Agent(
        name="Reviewer Agent",
        model=model,
        instructions=REVIEWER_INSTRUCTIONS,
        tools=[list_workspace_files, read_workspace_file],
    )

    tester = Agent(
        name="Tester Agent",
        model=model,
        instructions=TESTER_INSTRUCTIONS,
        tools=[list_workspace_files, read_workspace_file, run_workspace_command],
    )

    summarizer = Agent(
        name="Coordinator Agent",
        model=model,
        instructions=SUMMARIZER_INSTRUCTIONS,
    )

    return AgentTeam(
        planner=planner,
        coder=coder,
        reviewer=reviewer,
        tester=tester,
        summarizer=summarizer,
    )
