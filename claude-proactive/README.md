# Claude Proactive

Claude should use the tools it already has, recover from ordinary errors, and deliver checked work. This pack does not grant tools, access, or permissions. Nothing here changes a Claude account or workspace until installed there.

- **[proactive-agency](dist/proactive-agency.zip)** merges proactive agency, unblock-yourself, and creative workaround guidance. It covers obtaining inputs, downloading where allowed, selecting dependencies, executing, and handling real obstacles without handing off routine work.
- **[verify-deliverables](dist/verify-deliverables.zip)** tells Claude how to check and return what it actually produced.

Use the always-on or system instructions as well: skills are selected when relevant and may not activate on every turn. The two ZIPs are the same for Claude chat and the Skills API. Upload **one at a time**, without repacking or putting them inside a second ZIP.

## Claude.ai and Desktop

1. Enable **Code execution and file creation** (also labeled **Create and edit files**) if allowed by the plan and administrator. Open **Customize → Skills** (or the Skills section in your layout), choose **+ → Create skill → Upload a skill**, and upload and enable each ZIP. See [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).
2. Paste [always-on.md](guidance/always-on.md) into **Settings → Your Claude → Instructions** for account-wide behavior (older layout: **Account → Instructions for Claude**), or into **Project instructions** for only that project. See [personalization](https://support.claude.com/en/articles/10185728-use-claude-s-personalization-features).
3. In a chat with a file already attached, try: “Extract the totals, check them against the source, and attach the resulting CSV.” The result should be an attached, checked CSV, not a command for you to run.

Chat network access varies by product, plan and organization policy. A skill does not give chat access to your computer or enable disabled connectors.

## Console / Claude Platform

1. Register each ZIP as a private workspace skill using [Create Skill](https://platform.claude.com/docs/en/api/skills/create) (`POST /v1/skills`, multipart `files[]`). If your client only accepts individual files, supply each `SKILL.md` with the relative path `<skill-name>/SKILL.md`; sending a bare file name loses the required directory. Keep each returned `skill_*` ID and the version ID. The [Managed Agents skills guide](https://platform.claude.com/docs/en/managed-agents/skills) also documents ZIP uploads and the Anthropic CLI alternative.
2. **Messages API:** include code execution in `tools` and add both IDs to `container.skills` with `type: "custom"`. Pin the `version` after testing; the examples in the [API skills guide](https://platform.claude.com/docs/en/build-with-claude/skills-guide) show the full request. Put [console-system-prompt.md](guidance/console-system-prompt.md) into the request's top-level `system` field. For generated files, read the file IDs in tool results and serve the files via the [Files API workflow](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/quickstart).
3. **Console Managed Agent builder:** attach the registered skills from your workspace's library and paste the system prompt into the agent's system prompt field. The supplied prompt's no-network sentence refers to Messages API code execution only; for a Managed Agent, replace it with “Use only the configured network, package and tool access.” See [Build in Console](https://platform.claude.com/docs/en/managed-agents/onboarding).

The Messages API code-execution sandbox has no internet or runtime package installs. Use installed packages and separately enabled web/connector tools, or give the application a bounded workflow that supplies input files. Managed Agents has [separate network configuration](https://platform.claude.com/docs/en/managed-agents/environments). The plain Workbench UI's support for custom ZIP uploads was not checked.

## Claude Code

Python 3 and a shell that expands `CLAUDE_PLUGIN_ROOT` (for example Bash on macOS, Linux or WSL) are needed for the hooks. Use a current Claude Code release; this pack uses the `last_assistant_message` Stop input.

Install from the feature branch in a Claude Code session:

```text
/plugin marketplace add CatCorner22/devin#devin/1797443739-claude-proactive
/plugin install proactive-agency@catcorner22-tools
/reload-plugins
```

When the marketplace is on the default branch, the unpinned command is `/plugin marketplace add CatCorner22/devin`. A private repository requires existing Git access. To test from a local checkout without installing, start `claude --plugin-dir ./claude-proactive` from the repository root. Open a fresh session to pick up SessionStart instructions.

- **SessionStart** supplies the standing proactive instructions.
- **Stop** looks for common phrases that delegate routine work. It can request one continuation; it exits without blocking when Claude reports that a Stop hook is already active. It ignores quoted/fenced text, explicit `Teaching:` responses, and lines labeled `Optional:`, `Blocked:`, `Tried:`, or `Approval required:`. Use those labels only when they are true. This is a wording heuristic, not a completion test or permission safeguard.
- **Optional settings:** merge [settings.example.json](guidance/settings.example.json) into `.claude/settings.local.json` for one trusted project. `acceptEdits` reduces routine edit prompts; existing policy and shell prompts still apply. The sample deny/ask lists match specific command forms only; they are not a sandbox, secret protection, or an exhaustive list. Review the effective rules with `/permissions`. This pack does not auto-approve via `PreToolUse` and does not enable bypass mode.
- **Optional project instructions:** append the [CLAUDE.md snippet](guidance/CLAUDE.md) to the working project's `CLAUDE.md` for persistent guidance with or without the plugin.

## Build and check

From the repository root:

```sh
python3 claude-proactive/scripts/package.py
python3 claude-proactive/scripts/package.py --check
python3 -m unittest discover -s tests
claude plugin validate --strict claude-proactive
claude plugin validate --strict .claude-plugin/marketplace.json
```

The check requires exactly one `<skill-name>/SKILL.md` in each archive for the current two text-only skills. It verifies UTF-8 metadata, a nonempty body, ZIP layout, size and CRC, and byte-for-byte agreement with the sources. The tests exercise the configured hook commands with input JSON. They do not stand in for a real Claude turn, account upload or policy check. See [research and source links](RESEARCH.md).
