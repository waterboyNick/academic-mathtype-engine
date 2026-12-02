# Agent workflows

## Codex

Copy the entire .agents/skills/academic-mathtype directory into the target repository's .agents/skills directory or into ~/.agents/skills for user-wide use. Open a new Codex session. Install the engine from the reviewed repository checkout or a locally built wheel and ask Codex to use the academic-mathtype skill.

## ChatGPT

The portable skill lives in skills/chatgpt/academic-mathtype. For eligible workspaces with skill upload enabled, upload the entire skill directory as a ZIP in the Skills interface. See [official ChatGPT guidance](https://help.openai.com/en/articles/20001066-skills-in-chatgpt). Availability depends on plan and workspace settings. For other accounts, attach SKILL.md and the reviewed source or wheel to a chat with Python execution enabled and explicitly request the workflow.

The instructions do not install packages or confer network access by themselves. If the execution environment cannot reach GitHub or PyPI, provide the reviewed source ZIP or wheel and dependencies as attachments. Do not claim an editable document until the generation and structural validation run. Windows desktop verification remains a separate step. No skill automatically rewrites a full manuscript; use a separate writing/layout system.

Use the installed CLI for version 1.0.0. Start with `academic-mathtype doctor`. The frozen root engine is available for historical regressions. See [the verification record](../VALIDATION_REPORT.md) and [downstream migration notes](../ARCHITECTURE.md).
