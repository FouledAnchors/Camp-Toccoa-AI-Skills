# Camp Toccoa player data design (handoff)

## Where things stand
- **Repo:** https://github.com/FouledAnchors/Camp-Toccoa-AI-Skills It holds agent rules only; read `AGENTS.md` first. The game code exists only in Roblox Studio, reached through the `Roblox_Studio` MCP server.
- **Status:** the design is agreed through discussion with the user. **Nothing is built yet.** This file is the agreed design.
- **Not yet done:** no Studio was connected, so the existing `PlayerDataManager`, `UserProfile`, `Config` and any Cmdr setup have **not been read**. AGENTS.md rule 7 says main systems must not be modified, so new data hooks their APIs and signals.

## Groups and ranks
Main group `4576377` ("United States MiIitary 1940's"). **Match ranks by rank number, never by name:** "Private " and "Captain  " have trailing spaces.

| # | Rank | # | Rank |
|---|---|---|---|
| 0 / 1 | Guest / Member | 105 | Second Lieutenant |
| 5 | Private | 110 | First Lieutenant |
| 10 | Private First Class | 115 | Captain |
| 15 | Technician Fifth Grade | 120 | Major |
| 20 | Corporal | 125 | Lieutenant Colonel |
| 25 | Technician Fourth Grade | 130 | Colonel |
| 30 | Sergeant | 135 | Brigadier General |
| 35 | Technician Third Grade | 140 | Major General |
| 40 | Staff Sergeant | 145 | Lieutenant General |
| 45 | Technical Sergeant | 150 | General |
| 50 | First Sergeant | 155 | General of the Army |
| 60 | Master Sergeant | 200 / 250 / 252 / 253 / 254 | War Department / Combined Chiefs of Staff / General of the Armies / SCAP / Supreme Allied Commander |

1,306 of the 1,311 members are Privates. Technicians share a pay grade with NCOs but have no command authority.

## Decisions

### Worked out each session (not saved)
- **Username:** from the UserId. Save only `LastKnownName`, so staff can look up offline players.
- **Rank:** the main-group rank number, looked up in `Config.Ranks` (name, abbreviation, pay grade, insignia).
- **Branch:** from **rank number ranges** in the main group. `Config.Branches` gives each branch its own block of numbers; the Army is 5–155 today. Branches will be added to the group, so check Roblox's limit on roles per group first.
- **Unit, unit position and identity:** `Config.Units` maps each unit to its own Roblox group id. The player's role in that unit group is their identity and job.
- **Specialty** (MP, Cavalry, ...): set per unit in `Config.Units`. A `Priority` field decides between several units.

### Saved (keyed by UserId)
- **Service stripes:** `{Count, History = {{Change, By, Reason, At}}}`, given and taken away by hand, not worked out from time.
- **Awards and badges:** by id with `{Count, History}`, given by hand.
- **Enlistment date:** the group join date if Open Cloud membership `createTime` can be read (needs an API key; unverified). Otherwise first join to the game, set once.
- **Playtime:** `PlaytimeSeconds`, `FirstJoinAt`, `LastJoinAt`, `Sessions`.
- **Pay:** period pay by pay grade (`Config.Pay`) plus bonuses such as jump pay. Saved as `{Balance, LastPaidAt, History}`. **The pay interval is still open.**
- **Service history:** promotions, transfers, discipline and attendance, each with `By/At/Reason`. MP, promotion and award certificates will be made from these later.
- **Qualifications:** marksmanship by weapon, jumps, courses.
- **Combat record:** kills, deaths, wounds, operations, campaigns. **Counts only:** awards such as the Purple Heart are given by hand from these numbers.
- **Loadout:** issued by loadout and role. `Config.Loadouts` defines each loadout's gear and the role it needs. Only `Selected` is saved; it is re-checked on spawn, and a player who no longer qualifies falls back to the role's default.
- **Admin:** warnings and bans, plus `SchemaVersion`.

### Systems
- **Cmdr** is the admin tool: give or take stripes, awards and badges; log discipline, attendance and courses; adjust pay; view a player's record. Every command checks the caller's rank or unit on the server and writes a `By` history entry.
- **Server `ServiceRecordService`** and **client `ServiceRecordController`**, following the Mince conventions in AGENTS.md: `GetState` and `GetEvent`, no yielding in `Setup`, and UI built from `InterfaceHandler` elements.
- New Config tables: `Ranks`, `Branches`, `Units`, `Specialties`, `Awards`, `Badges`, `Courses`, `Pay`, `Loadouts`.

## Next steps
1. With Studio connected: run `list_roblox_studios`, confirm the Camp Toccoa place with the user, then read, without changing anything, `PlayerDataManager`, `UserProfile`, `Config`, any group or rank code, and whether Cmdr exists. Adjust this design to fit what's there.
2. Settle the remaining open items: the pay interval, branch rank-number blocks, and whether Open Cloud gives group join dates.
3. Build: Config tables, then the service and controller, then the Cmdr commands. Back up first, and ask before each change to the place (Team Create).

## Verification
Playtest with `start_stop_play` and check `get_console_output`. Check that rank, branch, unit and specialty resolve from the groups, and that data survives leaving and rejoining. Give and take a stripe and an award through Cmdr, check the history entries, and check that a player without permission is refused.
