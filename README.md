# Dive AI Skills

Agent instructions and skills for **Dive Testing** (Roblox placeId 95797560208295), a diving game built on the Mince framework.

This repository holds no game code. Roblox Studio is the only copy of the game; these files tell an AI agent (Claude Code or any agent that reads `AGENTS.md`) how to work in it safely.

## Quick start (Claude Code)

Turn on the MCP server in Roblox Studio and open the Dive Testing place. Then paste this prompt into Claude Code:

```text
Set me up to work on Dive Testing with the Dive AI Skills repository:
1. Clone https://github.com/Aquatica-Studios-LLC/Dive-AI-Skills into a folder I choose, and ask me where if I haven't said.
2. Add the Roblox Studio MCP server to that folder under the exact name Roblox_Studio. On Windows the command is cmd.exe /c "%LOCALAPPDATA%\Roblox\mcp.bat". On other systems, find Studio's MCP launcher and tell me what you used.
3. Tell me to restart Claude Code in the cloned folder so it picks up the server and CLAUDE.md.
```

After restarting, ask Claude Code to "list the connected Roblox Studios" and check that one has placeId 95797560208295. Keep the server name `Roblox_Studio`, because the skills refer to it by that name.

## What's here

| File | Purpose |
|---|---|
| `CLAUDE.md` | Project rules every agent follows: naming, file layout, hard rules, Studio and Team Create etiquette. |
| `AGENTS.md` | Points non-Claude agents at `CLAUDE.md`. |
| `.claude/skills/studio-workflow` | Picking the right place, reading and editing scripts in Studio, backups, working alongside others. |
| `.claude/skills/core-systems` | The Mince core systems and what not to modify. |
| `.claude/skills/components` | The tagged component pattern. |
| `.claude/skills/interface-elements` | Building new UI as `InterfaceHandler` elements with UI Labs stories. |
| `.claude/skills/mince-framework` | Events, functions and module loading. |
| `.claude/skills/atlas` | `ATLAS.md`, a one-page map of the game's systems, tags and screens, plus how to keep it current. |

## Using it

1. Clone this repository and open your agent in the cloned folder.
2. Open the Dive Testing place in Roblox Studio with the Studio MCP server connected.
3. Ask for what you need. The agent reads `CLAUDE.md` and loads the relevant skill on its own.

## Keeping it current

- When a system, tagged component or screen is added, removed or renamed, update `ATLAS.md` (the `atlas` skill describes how).
- When something listed under "Not in the place yet" in `CLAUDE.md` is imported, remove it from that list and from the matching skill.
- Change skills through pull requests so the team sees rule changes before agents start following them.
