# Camp Toccoa AI Skills

Agent instructions for **Camp Toccoa** (main systems place: Fort Toccoa: Systems, placeId 110162416652056), a World War 2 game built on the Mince framework.

This repository holds no game code. Roblox Studio is the only copy of the game; these files tell an AI agent (Claude Code or any agent that reads `AGENTS.md`) how to work in it safely.

## Quick start (Claude Code)

Turn on the MCP server in Roblox Studio and open the Fort Toccoa: Systems place. Then paste this prompt into Claude Code:

```text
Set me up to work on Camp Toccoa with the Camp Toccoa AI Skills repository:
1. Clone https://github.com/FouledAnchors/Camp-Toccoa-AI-Skills into a folder I choose, and ask me where if I haven't said.
2. Add the Roblox Studio MCP server to that folder under the exact name Roblox_Studio. On Windows the command is cmd.exe /c "%LOCALAPPDATA%\Roblox\mcp.bat". On other systems, find Studio's MCP launcher and tell me what you used.
3. Tell me to restart Claude Code in the cloned folder so it picks up the server and AGENTS.md.
```

After restarting, ask Claude Code to "list the connected Roblox Studios" and check that one has placeId 110162416652056. Keep the server name `Roblox_Studio`, because the instructions refer to it by that name.

## What's here

| File | Purpose |
|---|---|
| `AGENTS.md` | The project rules every agent follows: naming, file layout, hard rules, safe Studio and Team Create etiquette. |
| `CLAUDE.md` | Points Claude Code at `AGENTS.md` and the project memory. |
| `.claude/memory/` | Shared project memory, committed so the whole team sees it. |
| `thumbnail-pipeline-prompt.md` | A setup prompt for a thumbnail render pipeline. |

## Using it

1. Clone this repository and open your agent in the cloned folder.
2. Open the Fort Toccoa: Systems place in Roblox Studio with the Studio MCP server connected.
3. Ask for what you need. The agent reads `AGENTS.md` and loads any relevant skill on its own.

## Keeping it current

- If the main systems place changes, update the placeId in `AGENTS.md` and this README.
- When a workflow is worth reusing, add it as `.claude/skills/<name>/SKILL.md` and list it in the skills index in `AGENTS.md`.
- Change instructions through pull requests so the team sees rule changes before agents start following them.
