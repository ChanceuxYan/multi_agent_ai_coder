from __future__ import annotations

from dataclasses import dataclass

from agents import Runner

from .agents import AgentTeam
from .config import Settings
from .workspace import CommandResult, Workspace


@dataclass
class WorkflowState:
    plan: str = ""
    coder_output: str = ""
    review_output: str = ""
    tester_output: str = ""
    last_command_result: CommandResult | None = None
    changed_files: list[str] | None = None
    iterations_used: int = 0


def _approved(review_text: str) -> bool:
    upper = review_text.upper()
    return "APPROVED" in upper and "CHANGES_REQUESTED" not in upper


def _print_section(title: str, body: str) -> None:
    bar = "=" * 88
    print(f"\n{bar}\n{title}\n{bar}\n{body}\n")


async def run_coding_workflow(settings: Settings, workspace: Workspace, team: AgentTeam) -> WorkflowState:
    state = WorkflowState(changed_files=[])
    initial_snapshot = workspace.snapshot()

    file_list = workspace.list_files(max_files=300)
    planner_input = f"""
用户任务：
{settings.task}

当前 workspace：
{workspace.root}

当前文件列表：
{file_list}
""".strip()

    plan_result = await Runner.run(team.planner, input=planner_input, max_turns=8)
    state.plan = str(plan_result.final_output)
    _print_section("1. Planner Agent 输出", state.plan)

    coder_input = f"""
请根据计划实现代码。

用户任务：
{settings.task}

Planner 计划：
{state.plan}

当前文件列表：
{file_list}
""".strip()

    coder_result = await Runner.run(team.coder, input=coder_input, max_turns=30)
    state.coder_output = str(coder_result.final_output)
    _print_section("2. Coder Agent 首轮输出", state.coder_output)

    for iteration in range(1, settings.max_iterations + 1):
        state.iterations_used = iteration
        changed_files = workspace.changed_since(initial_snapshot)
        state.changed_files = changed_files
        changed_text = "\n".join(changed_files) if changed_files else "No changed files detected."

        review_input = f"""
请审查本轮代码变更。

用户任务：
{settings.task}

Planner 计划：
{state.plan}

Coder 输出：
{state.coder_output}

变更文件：
{changed_text}
""".strip()
        review_result = await Runner.run(team.reviewer, input=review_input, max_turns=20)
        state.review_output = str(review_result.final_output)
        _print_section(f"3.{iteration} Reviewer Agent 输出", state.review_output)

        command_ok = True
        tester_text = "Tests skipped by --no-tests."
        command_text = ""

        if settings.test_command:
            command_result = workspace.run_command(settings.test_command)
            state.last_command_result = command_result
            command_ok = command_result.ok
            command_text = command_result.to_text()

            tester_input = f"""
用户任务：
{settings.task}

测试命令输出：
{command_text}
""".strip()
            tester_result = await Runner.run(team.tester, input=tester_input, max_turns=12)
            tester_text = str(tester_result.final_output)

        state.tester_output = tester_text
        _print_section(f"4.{iteration} Tester Agent 输出", tester_text)

        if command_ok and _approved(state.review_output):
            break

        if iteration >= settings.max_iterations:
            break

        fix_input = f"""
请修复 Reviewer/Tester 指出的问题。只做必要修改。

用户任务：
{settings.task}

Planner 计划：
{state.plan}

上轮 Coder 输出：
{state.coder_output}

Reviewer 输出：
{state.review_output}

测试/命令输出：
{command_text or tester_text}
""".strip()
        fix_result = await Runner.run(team.coder, input=fix_input, max_turns=30)
        state.coder_output = str(fix_result.final_output)
        _print_section(f"5.{iteration} Coder Agent 修复输出", state.coder_output)

    final_changed = workspace.changed_since(initial_snapshot)
    state.changed_files = final_changed
    final_command = state.last_command_result.to_text() if state.last_command_result else "No command run."
    summary_input = f"""
用户任务：
{settings.task}

Planner 输出：
{state.plan}

Coder 最终输出：
{state.coder_output}

Reviewer 最终输出：
{state.review_output}

Tester 最终输出：
{state.tester_output}

最终变更文件：
{chr(10).join(final_changed) if final_changed else 'No changed files detected.'}

最终命令结果：
{final_command}
""".strip()
    summary_result = await Runner.run(team.summarizer, input=summary_input, max_turns=8)
    final_report = str(summary_result.final_output)
    _print_section("6. Coordinator Agent 最终报告", final_report)

    workspace.write_file(".ai_coder_last_report.md", final_report)
    return state
