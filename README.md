# Multi-Agent AI Coding 自动化系统

这是一个可直接运行的多 Agent AI Coding 系统 MVP。它使用 OpenAI Agents SDK 组织 5 个 Agent：

- **Planner Agent**：拆解需求、生成实施计划和验收标准。
- **Coder Agent**：读取/写入 workspace 文件，实现代码。
- **Reviewer Agent**：审查代码质量、安全风险和遗漏点。
- **Tester Agent**：分析测试输出，给出修复建议。
- **Coordinator Agent**：汇总最终交付报告。

系统会执行：Plan → Code → Review → Test → Fix 循环，并在 workspace 中写入 `.ai_coder_last_report.md`。

## 1. 安装

```bash
cd multi_agent_ai_coder
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY
```

Windows PowerShell：

```powershell
cd multi_agent_ai_coder
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## 2. 快速运行

在一个目标项目目录上运行：

```bash
python -m ai_coder.main \
  --workspace /path/to/your/project \
  --task "为这个 Python 项目增加一个 slugify 工具函数，并补充 pytest 单测" \
  --test-command "python -m pytest -q"
```

如果是空目录，也可以让它创建一个新项目：

```bash
mkdir /tmp/agent_demo
python -m ai_coder.main \
  --workspace /tmp/agent_demo \
  --task "创建一个 Python 包，提供 add(a,b) 函数，并添加 pytest 测试" \
  --test-command "python -m pytest -q"
```

## 3. 允许更多命令

默认只允许执行：`python`、`python3`、`pytest`。

如果你的项目需要 Node.js 测试：

```bash
python -m ai_coder.main \
  --workspace /path/to/project \
  --task "修复登录表单校验 bug" \
  --test-command "npm test" \
  --allow-command npm
```

## 4. 安全建议

这个系统会让 LLM 读写文件、运行测试命令。建议只在：

- Git 已提交或有备份的仓库；
- disposable workspace；
- 容器或虚拟机；
- 没有生产密钥的环境

中运行。

## 5. 目录结构

```text
multi_agent_ai_coder/
  ai_coder/
    agents.py
    config.py
    main.py
    prompts.py
    tools.py
    workflow.py
    workspace.py
  .env.example
  requirements.txt
  README.md
```
