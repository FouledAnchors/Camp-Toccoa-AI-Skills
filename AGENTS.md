# Camp Toccoa (Mince Roblox game)

These are the instructions for any AI agent (Claude Code, Codex, Cursor or another agent) working on Camp Toccoa. `CLAUDE.md` only points here, so this file is the single source of agent rules.

## What this is
- **Camp Toccoa** is a World War 2 Roblox game written in Luau on the Mince framework: `Mince:Get`, `GetEvent`, `GetFunction`, `GetState`, `Mince.Component`.
- The place is **Camp Toccoa** (placeId: **PENDING**). See "Place ID" below until the real id is filled in.
- **This repository holds no game code.** Roblox Studio is the source of truth and the only copy of the game. This folder holds agent instructions only. If anything here disagrees with what's in Studio, Studio wins: follow the code and flag the mismatch.
- Studio access is through the `Roblox_Studio` MCP server. Keep that exact name, because these instructions refer to it.

## Place ID
The placeId has not been assigned yet. Until it is:
- Identify the place by its name, **Camp Toccoa**, and confirm with the user that the Studio instance you found is the right one before calling any tool that changes the place.
- If more than one connected Studio could be Camp Toccoa, or none is, stop and ask.
- When the user gives the placeId, replace every `PENDING` placeholder in `AGENTS.md` and `README.md` with it, remove this section, and commit the change. From then on identify the place by placeId only, because place names in Studio change.

## Stack
- Client modules are mostly `*Controller` and server modules are mostly `*Service`. Some may be named `*Handler` or `*Manager`. Name new modules `*Controller` or `*Service`, and don't rename existing ones. Many systems have both a client and a server half, so check the other side.
- New UI is built from `InterfaceHandler` elements and validated in UI Labs. UI that predates this stays as it is unless the user asks for a conversion.
- Networking uses `GetEvent` / `GetFunction`. Don't add another networking library unless asked.

## Commands
- There are no build, test or lint commands. Check Studio changes with `get_console_output`, and playtest with `start_stop_play` when the change affects behaviour at runtime.

## Hard rules
Skills cite these numbers, so keep them stable.
1. Use PascalCase for functions, locals, scoped variables and parameters. Exceptions: `SCREAMING_SNAKE_CASE` constants, and `_camelCase` methods, which are allowed only when an init or setup method is too big and has to be split up (`:_controlConnections()` called from `:Init()`). Don't use `_camelCase` anywhere else, and never use `_` to mark a method private.
2. File header order: `-- Modules // Services`; `GetService` (longest name first); `require` (shortest first); `LocalPlayer` and other stray objects like PlayerModules or Control Modules, if needed; `Mince:Get()` (shortest first); `GetEvent`/`GetFunction`/`GetState`, with `:Extend()` sub-events under their parent.
3. No local lifecycle or event functions. Callable functions go on the returned module table. Exception: tiny pure helpers below the header (`Lerp`) with no events, stored state or side effects, used only in that file.
4. Singletons define methods with `:` (`.` only for a function passed straight to an event connection, like `MyController.PlayerAdded`) but never reference `self`; use the module table's name. Only classes, components and elements use `self`.
5. Assume GUI children exist. Never use `FindFirstChild` or `WaitForChild` on them. `WaitForChild` is fine for world models.
6. Never fetch ScreenGuis from `PlayerGui`. Use `InterfaceHandler:GetScreenGui()`.
7. Don't modify main systems: `PlayerDataManager`, `UserProfile`, `MarketManager`, `MarketHandler`, `GamepassManager`, `GamepassHandler`, `Statistics`, `InterfaceHandler`, or similar. Build an isolated system that hooks their signals and APIs. Exception: Config can be modified. If a main system seems wrong, stop and tell the user. Don't patch it or work around it silently.
8. No refactors. Fit the file's existing formatting and structure, and change only what the task needs. Don't let formatters or renames rewrite whole files.
9. Finish initialization in the first cycle: startup work goes in `Setup()` without yielding, because a slow `Setup` delays Mince's start and waiting components. To wait on something, connect a signal or spawn it separately. Almost never use `GameStart()`, which runs after every `Setup` or a 15-second timeout.
10. Make interactable objects tagged components. Find instances through tags and component APIs, not paths like `Workspace.Folder.Part`. `CreationParents = {game.Workspace}` is fine.

## Singleton layout
```lua
-- Modules // Services
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

local Mince = require(ReplicatedStorage.Modules.Mince)

local MyController = {}

function MyController:Method()
end

function MyController.PlayerAdded(Player: Player)
end

function MyController:Setup()
	Players.PlayerAdded:Connect(MyController.PlayerAdded)
end

return MyController
```
Define methods with `:`. Use `.` only for a function passed straight to an event connection, like `MyController.PlayerAdded`.

## Code conventions
- Annotate function parameters and return types, but leave out types that say nothing: no `: ()` return type, and no annotations at all on a function with no parameters and no return value.
- Use `warn()` for recoverable issues and expected edge cases. Use `error()` only for programmer mistakes.
- Server remote handlers validate all client input before processing.
- When copying an example, these conventions beat the example. If this file is factually wrong about the code, check the code and flag it.
- `MinceStaticDefiner` only exists to make storybooks work, which is why it doesn't follow some of these rules.
- `Mince:Get()` is safe from circular requires, so two modules can `Mince:Get()` each other. Don't check for cycles or work around them. Plain `require()` calls can still be circular.

## Working in Studio safely
- File sync is off. Read and edit scripts with Studio tools only. There is no local copy of the code, so never create one and never treat one as current.
- Call `list_roblox_studios` before other Studio tools, and retry if the list is empty or a name is null. Pick the Camp Toccoa instance as described under "Place ID". Its studio id changes whenever Studio reconnects, so get it fresh from the list rather than reusing an old one.
- This is a Team Create place and others may be in the session, so ask before changing the place.
- Never save or publish the place unless the user asks.
- Backups: before a risky change to a script, copy it into `ServerStorage._RemovedScripts` as `<ScriptName>_Before<Change>`. Put several scripts from one change in a `_Before<Change>` folder there. Removed UI, sounds and effects go in `_RemovedUI`, `_RemovedGui`, `_RemovedSounds` and `_RemovedEffects`.
- Nothing under `ServerStorage._Removed*` or `ServerStorage._MinceBackup*` is live code. Never edit it, and ignore search results from it.
- Learn only what the task needs. Don't read core systems up front.
- Historical accuracy matters for a WW2 setting, but gameplay code comes first: don't rename systems, assets or ranks for accuracy unless the user asks.

## Skills repository
This folder is the git repository `https://github.com/FouledAnchors/Camp-Toccoa-AI-Skills` (remote `origin`, branch `main`).
- Whenever you change `AGENTS.md`, `CLAUDE.md`, `README.md` or anything under `.claude/`, commit and push before ending the turn.
- Commit only the files you changed, with a message that says what changed and why. Then run `git pull --rebase origin main` to pick up anyone else's changes, then `git push origin main`. Pulling before committing fails while you have uncommitted edits.
- If the pull hits a conflict, or the push is rejected or needs sign-in, stop and tell the user. Never force-push, and never rewrite history that is already on the remote.
- This applies to this repository only. Studio changes are not pushed anywhere.
- If `git` isn't on PATH, use `C:\Program Files\Git\cmd\git.exe`.

## Skills index
To save a workflow the user made, write `.claude/skills/<name>/SKILL.md` and add one line here saying when to read it.
- `.claude/skills/embroidery-patch-skill/SKILL.md` (Embroidery Patch Skill): read it when making or changing sleeve ranks, ribbons, service stripes, metal badges (jump wings, infantry badges, marksmanship badges and bars, unit citations) or any other embroidered or woven insignia.
- `thumbnail-pipeline-prompt.md`: a setup prompt for building a thumbnail render pipeline. Read it only when the user asks for thumbnails.

## Project memory
Memory for this project lives in `.claude/memory/`, not in a per-user memory folder. Save new project memories there (one file per fact) and add one line to `.claude/memory/MEMORY.md`. They are committed and pushed like any other `.claude/` change, so the whole team sees them; keep personal details out.
