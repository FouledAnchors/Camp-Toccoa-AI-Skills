# Dive Testing (Mince Roblox game)

## Stack
- A Roblox game in Luau on the Mince framework: `Mince:Get`, `GetEvent`, `GetFunction`, `GetState`, `Mince.Component`.
- The place is **Dive Testing** (placeId 95797560208295). Its name in Studio changes (it has shown as "Dive Testing", "Place1" and "Dive [Main]"), so always identify it by placeId. Roblox Studio is the source of truth for this codebase and the only copy of the game. This folder holds agent instructions only, with no game code. If anything here disagrees with what's in Studio, Studio wins: follow the code and flag the mismatch.
- Client modules are mostly `*Controller` and server modules are mostly `*Service`. A few are named `*Handler` (client, such as `SoundHandler`) or `*Manager` (`BindManager` on the client, `PlayerDataManager` and `BigFishManager` on the server). Name new modules `*Controller` or `*Service`, and don't rename existing ones. Many systems have both halves, so check the other side.
- New UI is built from `InterfaceHandler` elements and validated in UI Labs. UI that predates this, such as `DiveHudHandler`, stays as it is unless the user asks for a conversion.
- Networking uses `GetEvent` / `GetFunction`. ByteNet is a standalone library used only by `BoidPackets` for fish batches. It isn't part of Mince, so don't add to it unless asked.
- Studio access is through the `Roblox_Studio` MCP server.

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

## Studio
- File sync is off. Read and edit scripts with Studio tools only. There is no local copy of the code, so never create one and treat it as current.
- Call `list_roblox_studios` before other Studio tools, and retry if the list is empty or a name is null. Use the instance whose name ends in `(placeId: 95797560208295)`, whatever the rest of its name is. Its studio id changes whenever Studio reconnects, so get it fresh from the list rather than reusing an old one. If no instance has that placeId, or more than one does, stop and ask.
- This is a Team Create place and others may be in the session, so ask before changing the place.
- Backups: before a risky change to a script, copy it into `ServerStorage._RemovedScripts` as `<ScriptName>_Before<Change>`. Put several scripts from one change in a `_Before<Change>` folder there. Removed UI, sounds and effects go in `_RemovedUI`, `_RemovedGui`, `_RemovedSounds` and `_RemovedEffects`.
- Nothing under `ServerStorage._Removed*` or `ServerStorage._MinceBackup_v0_2` is live code. Never edit it, and ignore search results from it.
- Learn only what the task needs. Don't read core systems up front.

## Skills repository
This folder is the git repository `https://github.com/Aquatica-Studios-LLC/Dive-AI-Skills` (remote `origin`, branch `main`).
- Whenever you change `CLAUDE.md`, `AGENTS.md`, `README.md` or anything under `.claude/` (including `ATLAS.md` edits made by a subagent), commit and push before ending the turn. The user has given standing approval for these pushes.
- Commit only the files you changed, with a message that says what changed and why. Then run `git pull --rebase origin main` to pick up anyone else's changes, then `git push origin main`. Pulling before committing fails while you have uncommitted edits.
- If the pull hits a conflict, or the push is rejected or needs sign-in, stop and tell the user. Never force-push, and never rewrite history that is already on the remote.
- This applies to this repository only. Studio changes are not pushed anywhere.
- If `git` isn't on PATH, use `C:\Program Files\Git\cmd\git.exe`.

## Skills index
- `.claude/skills/studio-workflow/SKILL.md`: read when learning the game, using Studio tools or editing scripts.
- `.claude/skills/core-systems/SKILL.md`: read when using a system listed in rule 7.
- `.claude/skills/interface-elements/SKILL.md`: read when creating elements or UI Labs stories, or making UI generally.
- `.claude/skills/interface-elements/STYLE.md`: read before building or restyling any GUI (font, palette, strokes, layout).
- `.claude/skills/interface-elements/EFFECTTEXT.md`: read before drawing text with per-letter effects or changing `EffectText` / `WaveText`.
- `.claude/skills/components/SKILL.md`: read before creating or changing a tagged component.
- `.claude/skills/mince-framework/SKILL.md`: read before using events or functions.
- `.claude/skills/atlas/ATLAS.md`: read before searching the code to find a system.
- `.claude/skills/atlas/SKILL.md`: read after adding, removing, renaming or changing the job of a system, tagged component or screen.
- `.claude/skills/gun-rigging/SKILL.md`: read when rigging, auditing or fixing a gun Tool (Animations, HANDLE, welds, sounds, shell, muzzle). Uses the M16A1 as the reference rig.
- `.claude/skills/minimap-render/SKILL.md`: read when re-rendering or restyling the minimap image, or using `Config.Shared.Minimap`.
- To save something new the user made, write `.claude/skills/<name>/SKILL.md` and add one line here.

## Project memory
Memory for this project lives in `.claude/memory/`, not in the per-user auto-memory folder under `~/.claude/projects/`. Save new project memories here (one file per fact, same frontmatter format) and add one line to the index. They are committed and pushed like any other `.claude/` change, so the whole team sees them; keep personal details out.

@.claude/memory/MEMORY.md
