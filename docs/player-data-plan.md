# Camp Toccoa player data design (handoff)

## Where things stand
- **Repo:** https://github.com/FouledAnchors/Camp-Toccoa-AI-Skills It holds agent rules only; read `AGENTS.md` first. The game code exists only in Roblox Studio, reached through the `Roblox_Studio` MCP server.
- **Status:** the design is agreed through discussion with the user. **Nothing new is built yet.**
- **Studio survey done (2026-12-20, read only, nothing changed)** on Fort Toccoa: Systems (placeId 110162416652056). What it found is under "What's already in Studio", and the design below is adjusted to fit it. Open decisions are listed under "Decisions still open".
- AGENTS.md rule 7: main systems (`PlayerDataManager`, `UserProfile`, `Statistics`, ...) are not modified. New code hooks their APIs and signals.

## What's already in Studio
### Main systems (hook into, don't edit)
- **`PlayerDataManager`** (`ServerScriptService.Runtime.Source.Core`): ProfileService, store `ReleaseMainGameData`, key `PID:<UserId>`.
  - Signals: `ProfileLoading`, `ProfileLoaded`, `ProfileReleased`, `ProfileReset`, `DataUpdated`, `LocalDataLoaded`.
  - Reading: `GetProfileDataIfExists(Player)` (no yield), `GetProfileData(Player)` (yields).
  - Sync to the client: `UpdatePlayer(Player, Index)`, `SchedulePlayerUpdate`, `PartialUpdate` + `Capture`.
  - **Offline edits:** `SendGlobalUpdate(UserId, Key, Contents)` and `HandleGlobalUpdate(Key, Fn)`. The update is applied when the player next loads. Use this for Cmdr commands on offline players.
  - `WhenReleasing(Fn)` runs before a profile is released.
  - `Signatures` is a per-profile migration hook, but it lives inside the main system, so don't add to it.
  - Saved template today: `Statistics.TotalPlayTime`, `Currencies` (Gems, Coins), `FirstOpen`, `GamepassOwnership`, `ProductReceipts`, `ProductHistory`.
- **`LocalPlayerData`** (session only): sets `GroupRole` / `GroupRank` from `Roles[1]` of `GetRolesInGroupAsync(UserId, game.CreatorId)`.
- **`UserProfile`** (client): mirrors the saved data. `UserProfile:Upon(Index, Fn)` fires now and on every change.
- **`Statistics`**: already adds playtime to `Statistics.TotalPlayTime` every 5 minutes, and `Statistics:Record(Player, Name, Value)` adds any counter.

### Prototype systems (can be changed)
- **`SoldierService`** (server, marked PROTOTYPE, nothing calls it yet): saves under profile index `Soldier`:
  - `Service = {Branch, EnlistedOn, PriorService, OverseasTime}`, with `Enlist`, `Discharge` and `GetServiceTime`.
  - `Qualifications[Id] = {On}`, with `AddQualification`.
  - `Awards[Id] = {{On, By, Reason}, ...}`, with `GrantAward` and `RevokeAward`. Rank checks use each award's `GrantRank` / `RevokeRank`, and officers can't change their own awards.
  - `ServiceHistory` entries `{On, Event, Id, By}`, **trimmed to the last 50**.
  - `GetAwards` works out stripes, overseas bars and marksmanship from the record.
  - Fills in missing fields each time the record is read, instead of keeping a schema version.
- **`Config.Shared.Awards`** (`ReplicatedStorage.Runtime.Config.Shared`): `GroupID = 4576377`, `Reasons`, `Qualifications` (Rifle) and a starter `Catalog` (Silver Star, Good Conduct, Distinguished Unit Citation, Marksmanship, Service Stripe, Overseas Bar). The ranks and lengths of service in it are placeholders.
- **`IDCardService`** + server `Config.IDCard` (`ServerScriptService.Runtime.Config`): reads the **group join date through Open Cloud** (`groups/{id}/memberships`, `createTime`) with the Creator Hub secret `GroupReadKey`. It uses that date until the player enlists, then uses `EnlistedOn`.

### Not there yet
- **Cmdr** is not in the place, and `wally.toml` declares no packages. It has to be added by hand.
- No `Ranks`, `Branches`, `Units`, `Specialties`, `Pay` or `Loadouts` config.

### Problems to raise with the owner (main-system code, not patched)
- `LocalPlayerData.new` calls `GetRolesInGroupAsync` with no `pcall`, inside `PlayerAdded`. If it fails, that player's profile never loads.
- Three rank lookups disagree. `LocalPlayerData` and `IDCardService` take `Roles[1]`, assuming it is the highest role. `SoldierService` takes the highest `Rank` number. Each player also triggers three separate group calls.

## Groups and ranks
Main group `4576377` ("United States MiIitary 1940's"). Players can hold several roles at once. The Roles page has sections: staff roles (War Department and above), category roles, branches (Army, Navy, Marine Corps), Joint Chiefs, and **the ranks section, Private to General of the Army**.

**Ranks are names everywhere (decided 2026-12-21).** Config, code, saved data and Cmdr refer to a rank by its PascalCase key in `Config.Ranks.ByName` (`SecondLieutenant`, `BrigadierGeneral`, ...). No group numbers are used.
- **Rank roles are public (decided 2026-12-21)**, so `SoldierService:GetMainGroupRoles` reads them with `GroupService:GetRolesInGroupAsync`, which returns only public roles. Open Cloud with `GroupReadKey` was tried and dropped: it adds a key that can break every player's rank, a shared rate limit, and a secret Studio needs.
- **Matched by name:** a role is a rank when its name matches the rank's `DisplayName`; spaces at either end are ignored ("Private " and "Captain " have trailing spaces). Renaming a rank role in the group means changing its `DisplayName` too. Roles that match no rank (Member, categories, branches, Joint Chiefs) are ignored.
- **Order:** `Config.Ranks.Order` lists the ranks lowest to highest. It picks the highest rank a player holds and drives "this rank or higher" checks (`SoldierService:IsRankAtLeast`). Roblox says a role's rank number doesn't set its place in the hierarchy any more.
- **Two ranks per player (decided 2026-12-21):**
  - **Rank** (`SoldierService:GetRank`, `Ranks[Player]`, and the `Rank` player attribute for the client): the highest rank held, staff included. Decides permissions and Cmdr access, and is the `ByRank` saved in history and award grants.
  - **Service rank** (`SoldierService:GetServiceRank`, `ServiceRanks[Player]`): the highest rank held outside staff (`Grade = StaffGrade`, `"Staff"`). **Decides uniform insignia and pay.** Staff who hold no other rank wear and are paid as their staff rank. Example: War Department + Technician Third Grade has War Department permissions and wears and is paid as T/3.
- A player holding no rank role (guests, plain Members) gets the rank `"None"`: no pay, no permissions, enlisted uniform with no insignia. `nil` still means the rank couldn't be loaded.
- Unit `MinRank` in `Config.Units` stays a number: it's a rank in that unit's own (public) group.

| Key (in `Order`) | Group role | Key (in `Order`) | Group role |
|---|---|---|---|
| `Private` | Private | `FirstLieutenant` | First Lieutenant |
| `PrivateFirstClass` | Private First Class | `Captain` | Captain |
| `TechnicianFifthGrade` | Technician Fifth Grade | `Major` | Major |
| `Corporal` | Corporal | `LieutenantColonel` | Lieutenant Colonel |
| `TechnicianFourthGrade` | Technician Fourth Grade | `Colonel` | Colonel |
| `Sergeant` | Sergeant | `BrigadierGeneral` | Brigadier General |
| `TechnicianThirdGrade` | Technician Third Grade | `MajorGeneral` | Major General |
| `StaffSergeant` | Staff Sergeant | `LieutenantGeneral` | Lieutenant General |
| `TechnicalSergeant` | Technical Sergeant | `General` | General |
| `FirstSergeant` | First Sergeant | `GeneralOfTheArmy` | General of the Army |
| `MasterSergeant` | Master Sergeant | *Staff:* `WarDepartment` | War Department |
| `SecondLieutenant` | Second Lieutenant | *Staff:* `CombinedChiefsOfStaff` | Combined Chiefs of Staff |
| | | *Staff:* `GeneralOfTheArmies` | General of the Armies |
| | | *Staff:* `SupremeCommanderAlliedPowers` | Supreme Commander for the Allied Powers |
| | | *Staff:* `SupremeAlliedCommander` | Supreme Allied Commander |

Each entry also has `DisplayName`, `Abbreviation`, `Grade` (1943 pay grade, or `Officer` / `General Officer` / `Staff`), optional `Technician`, and optional `Insignia` (a model in `ReplicatedStorage.Assets.Ranks`). `HeadquartersRank = "BrigadierGeneral"`.

1,306 of the 1,311 members are Privates. Technicians share a pay grade with NCOs but have no command authority.

## Decisions

### Build on what's there
- **Extend `SoldierService`; don't add a separate `ServiceRecordService`.** It already owns the `Soldier` profile index and is the only system meant to change a soldier's record. The client half is a new `ServiceRecordController` that listens with `UserProfile:Upon("Soldier", ...)`.
- **One rank lookup.** `SoldierService:GetRank` / `GetServiceRank` (the player's public main-group roles in a `pcall`, matched to `Config.Ranks` by name) is the only lookup new code uses, cached once per session. `IDCardService` now uses it too. Tell the owner about the `Roles[1]` assumption in `LocalPlayerData` and `IDCardService`.
- **Playtime:** use `Statistics.TotalPlayTime`. Add only `FirstJoinAt`, `LastJoinAt` and `Sessions` to the `Soldier` record.
- **Enlistment date:** use `IDCardService:GetJoinTime` (Open Cloud). Fall back to first join only if it returns nil.
- **Offline Cmdr edits:** use `PlayerDataManager:SendGlobalUpdate`, with one handler registered through `HandleGlobalUpdate`.
- **Config:** shared tables go in `ReplicatedStorage.Runtime.Config.Shared`. Server-only values (API secrets, permission ranks the client shouldn't see) go in `ServerScriptService.Runtime.Config`.

### Worked out each session (not saved)
- **Username:** from the UserId. Save only `LastKnownName`, so staff can look up offline players.
- **Rank and service rank:** rank names from the player's group roles through `Config.Ranks` (see "Groups and ranks").
- **Branch:** from the player's **main unit** (decided 2026-12-20). Each unit in `Config.Units` has a `Branch` field, and the player's branch is the `Branch` of their main unit. A player in no unit, and staff, (or whose main unit has no `Branch`) falls back to `Config.Ranks.DefaultBranch = "Army"` (decided 2026-12-20). There is no `Config.Branches` table and the branch is never saved: this replaces both the earlier rank-number blocks and the saved `Service.Branch = "Army"` in the prototype. Adding a branch is a config change: give its units that `Branch`.
- **Unit, unit position and identity:** `Config.Units` maps each unit to its own Roblox group id. The player's role in that unit group is their identity and job. **Units (2026-12-21), all Army:**

  | Key | Unit | Group | Counts from (`MinRank`) | `Specialty` | `Patches` |
  |---|---|---|---|---|---|
  | `Airborne101st` | 101st Airborne Division | 808917328 | 1, any member | Infantry | `Patch_Airborne_Tab`, `Patch_101st_Airborne` |
  | `Armored2nd` | 2nd Armored Division | 4091121 | 2: Member and Placement share rank 1 | Armor | `Patch_2nd_Armored` |
  | `Infantry3rd` | 3rd Infantry Division | 3222069 | 6: Placement is rank 5 | Infantry | `Patch_3rd_Infantry` |
  | `FirstSpecialServiceForce` | First Special Service Force | 1026511586 | 1, any member | Infantry | `Patch_First_Special_Service_Force`, `Patch_Kiska_Task_Force` (right sleeve) |
  | `StrategicServices` | Office of Strategic Services | 925400903 | 1, any member | none (US pins only) | `Patch_OSS` |
  | `MilitaryPolice` | Military Police | 706148157 | 1, any member | MP | none yet |

  **Unplaced members don't count (decided 2026-12-21):** a player is in a unit only once placed in a regiment, staff or command role. `MinRank` is a number in the unit's own group. `Patches` names the models in `ReplicatedStorage.Assets.UnitPatches` worn on every uniform. The specialty pins for 101st and FSSF were picked by the agent and can be changed.

  **Unit roles (decided 2026-12-21):** a unit's `Roles` are extra roles in its group, by exact public role name, each with its own `Patches`. `Airborne101st` has `Pathfinder` (tab, 101st and Pathfinder patches; `NoServiceStripes`, so enlisted pathfinders wear no stripes) and `Infantry3rd` has `3rd Rangers Battalion` (Ranger patch). **The 101st group has no public Pathfinder role yet, and the 3rd Rangers Battalion role is rank 1 while Infantry3rd counts from 6**, so rangers also need a placed role. Staff of Combined Chiefs of Staff and above wear `Config.Uniforms.StaffPatches` (SHAEF) instead, as staff have no main unit.
- **Specialty** (MP, Cavalry, ...): set per unit in `Config.Units`, taken from the main unit. **A player in no unit, or whose unit has no `Specialty`, has none and wears the US pins only (decided 2026-12-21; `Config.Specialties.Default = nil`).** Officers of `Config.Specialties.GeneralRank` (`BrigadierGeneral`) and above wear the General Staff specialty.
- **Main unit:** **soldiers are in one unit only; only staff may be in several (decided 2026-12-21).** Staff (`Config.Ranks` `StaffGrade`: War Department and above, `SoldierService:IsStaff`) have no main unit; their ID card designation is their staff rank. Everyone else's ID card shows their unit, or `DefaultDesignation` with none. The groups enforce the one-unit rule, not the game: if a soldier is in two anyway, a unit with `Override = true` wins, then the highest `Priority` (OSS 60, FSSF 50, 101st 40, MP 30, 2nd Armored and 3rd Infantry 20). `MinRank` decides whether a player counts as in the unit at all. The main unit sets branch and specialty only; permissions still check every unit the player is in.

### Saved (under the `Soldier` profile index, keyed by UserId)
- **Service stripes: earned over time (decided 2026-12-20).** Nothing is saved for them. As in the prototype, `SoldierService:GetAwardCount` works them out from service time (`ServiceStripe.TimeSource = "Service"`, one per `SecondsEach`). Service time is `PriorService` plus time since `EnlistedOn`, so it keeps counting while the player is offline. **One stripe per 6 months of service:** change `ServiceStripe.SecondsEach` in `Config.Shared.Awards` from `365 * DAY` to `182 * DAY`. At most 6 (`MaxCount`).
- **No overseas bars (decided 2026-12-21):** not worth doing. The `OverseasBar` award and `Service.OverseasTime` were removed; old saves still hold an unused `OverseasTime = 0`.
- **Uniform and headgear picks:** `Soldier.Uniform` (a key of `Config.Uniforms.Types`, default `M41`) and `Soldier.Headgear` (a key of `Config.Headgear.Types`; nil means none). Both are saved once the soldier picks one, through `SoldierService:SetUniform` / `SetHeadgear`.
- **Awards and badges (format decided 2026-12-20):** by id, keeping the prototype's list of grants. The count is the list length, and revoking removes the newest grant. Each grant is:
  ```lua
  { On = os.time(), By = Officer.UserId, ByName = Officer.Name, ByRank = "Captain", Reason = "Valor" }
  ```
  `ByRank` is the officer's rank name (grants saved before 2026-12-21 hold a number; nothing reads them yet). `ByName` and `ByRank` are recorded at the time of the grant (rank from the one rank lookup), so the record still reads correctly after the officer is renamed or promoted. `Reason` is a key of `Config.Awards.Reasons`, as in the prototype. Keep `Config.Awards.Catalog` and its `GrantRank` / `RevokeRank` checks. `GrantAward` needs `ByName` and `ByRank` added; nothing calls it yet, so no saved data needs migrating.
  - **Certificates (2026-12-23):** a grant made from a signed certificate also has `Citation` (the typed reason) and `CertificateId`, which stops one certificate from granting twice. `SoldierService:GrantCertificate` makes them.
- **Mail (2026-12-23):** `Soldier.Mail` holds certificates turned in at the mail room. Nothing shows it yet; the mailbox isn't built. See `.claude/memory/certificates.md`.
- **Enlistment:** `Service.EnlistedOn` and `PriorService` stay as in the prototype.
- **Playtime extras:** `FirstJoinAt`, `LastJoinAt`, `Sessions`.
- **Pay:** period pay by pay grade (`Config.Pay`) plus bonuses such as jump pay. Kept apart from the existing `Currencies` (Gems/Coins).
  - **Paid every 7 minutes of time in game (decided 2026-12-20):** `Config.Pay.Interval = 420`. Like jail time, only time in game counts.
  - Saved as `{Balance, Progress, LastPaidAt, TotalPaid}`. `Progress` holds the seconds toward the next payday, so leaving at minute 5 and rejoining continues from minute 5.
  - Regular paydays happen about 8 times an hour, so they are **not** written to the service history; `TotalPaid` keeps the running total. Manual changes by staff (Cmdr pay adjustments) are written to the history with who made them and why.
  - **Base pay (decided 2026-12-20): the 1943 US Army base pay chart.** Enlisted amounts are the chart's monthly base pay. Officer amounts are the chart's yearly pay divided by 12. Technicians get the pay of their grade.
  - **One payday pays one month of base pay** (assumed; a `Config.Pay.Scale` multiplier, default 1, changes it without editing the table).
  - Amounts are stored in **cents** as whole numbers, so officer pay like $166.67 never builds up rounding errors in `Balance`.

    | Key (`ByRank`) | Rank | Chart | Per payday | `Config.Pay` (cents) |
    |---|---|---|---|---|
    | `None` | Guest / Member | — | none | — |
    | `Private` | Private | $50 / month | $50.00 | 5000 |
    | `PrivateFirstClass` | Private First Class | $54 / month | $54.00 | 5400 |
    | `TechnicianFifthGrade` | Technician Fifth Grade | $66 / month (5th grade) | $66.00 | 6600 |
    | `Corporal` | Corporal | $66 / month (5th grade) | $66.00 | 6600 |
    | `TechnicianFourthGrade` | Technician Fourth Grade | $78 / month (4th grade) | $78.00 | 7800 |
    | `Sergeant` | Sergeant | $78 / month (4th grade) | $78.00 | 7800 |
    | `TechnicianThirdGrade` | Technician Third Grade | $96 / month (3rd grade) | $96.00 | 9600 |
    | `StaffSergeant` | Staff Sergeant | $96 / month (3rd grade) | $96.00 | 9600 |
    | `TechnicalSergeant` | Technical Sergeant | $114 / month (2nd grade) | $114.00 | 11400 |
    | `FirstSergeant` | First Sergeant | $138 / month (1st grade) | $138.00 | 13800 |
    | `MasterSergeant` | Master Sergeant | $138 / month (1st grade) | $138.00 | 13800 |
    | `SecondLieutenant` | Second Lieutenant | $1,800 / year | $150.00 | 15000 |
    | `FirstLieutenant` | First Lieutenant | $2,000 / year | $166.67 | 16667 |
    | `Captain` | Captain | $2,400 / year | $200.00 | 20000 |
    | `Major` | Major | $3,000 / year | $250.00 | 25000 |
    | `LieutenantColonel` | Lieutenant Colonel | $3,500 / year | $291.67 | 29167 |
    | `Colonel` | Colonel | $4,000 / year | $333.33 | 33333 |
    | `BrigadierGeneral` | Brigadier General | $6,000 / year | $500.00 | 50000 |
    | `MajorGeneral` | Major General | $8,000 / year | $666.67 | 66667 |
    | `LieutenantGeneral` | Lieutenant General | $8,000 / year | $666.67 | 66667 |
    | `General` | General | $8,000 / year | $666.67 | 66667 |
    | `GeneralOfTheArmy` | General of the Army | not on the chart | $666.67 (assumed: same as General) | 66667 |
    | `WarDepartment` and above | War Department and above | not on the chart | $666.67 (same as General) | 66667 |

  - The chart's extras are **not** included yet: longevity (+5% per 3 years of service, up to 30 years), foreign service (+20% enlisted, +10% officers), flying pay (+50%), officers' subsistence and rent allowances, and jump pay (not on this chart). They can be added later as bonuses in `Config.Pay`.
  - **Jailed players are not paid (decided 2026-12-20).** While a player has an active `MPArrest`, their pay `Progress` doesn't advance, so jail time never counts toward a payday. Progress resumes from where it stopped on release.
  - Still open: which bonuses to add.
- **Service history (decided 2026-12-20): every entry is kept forever, in its own DataStore, not in the profile.** It covers promotions, transfers, discipline, attendance, qualifications and every award change. Certificates are made from it.
  - **Entry:** the prototype's fields plus the awarder details and a reason, matching award grants:
    ```lua
    { On = os.time(), Event = "AwardGranted", Id = "SilverStar", By = 12345, ByName = "Name", ByRank = "Captain", Reason = "Valor" }
    ```
    Entries saved before 2026-12-21 hold `ByRank` as a number; `GetHistoryPage` turns it into the name when read. No data is migrated.
  - **Store (as built):** one data store per player, `ServiceHistory_<UserId>`, with key `Meta = {Count, Pages}` and pages `Page_1`, `Page_2`, ... of 100 entries each (about 15 KB). Adding an entry first reserves its place in `Meta` with `UpdateAsync`, then appends to that page with `UpdateAsync`, so pages stay exact when several servers write at once. No page gets near the 4 MB limit, so the history never needs trimming.
  - **No pointer in the profile:** `Meta` lives in the store, so offline players need nothing from their profile. The prototype's `ServiceHistory` list is removed; any old entries in it are moved to the store the first time the record is read.
  - **Not sent to the client.** Joins, syncs and autosaves stay the same size. The record view and certificates load pages on demand through a `GetFunction`, newest page first, and the server checks the caller may see that record.
  - **Offline players:** history is written straight to the store, so it needs no global update.
  - **Write queue:** entries go through a queue in `SoldierService` that retries failed writes with backoff and keeps within the DataStore write budget (about 60 plus 10 per player each minute, per server). This matters when attendance is logged for a whole formation at once. The award or promotion itself is already in the profile, so a delayed history write never loses it.
  - **Deletion requests (GDPR):** every `UpdateAsync` returns the player's UserId as the key's user ids. For automatic right-to-be-forgotten deletion, **register a Standard Data Store template `ServiceHistory_{UserId}`** in Creator Hub > Configurations > Data stores manager > RTBF Deletion. It deletes the player's whole history store. Not registered yet.
- **Qualifications:** marksmanship by weapon, jumps, courses. Marksmanship is built (see "marksmanship badges" in the log): `Qualifications[Weapon] = {Grade, On, By, ByName, ByRank}`.
- **Combat record:** kills, deaths, wounds, operations, campaigns. **Counts only:** awards such as the Purple Heart are given by hand from these numbers.
- **Loadout:** issued by loadout and role. `Config.Loadouts` defines each loadout's gear and the role it needs. Only `Selected` is saved; it is re-checked on spawn, and a player who no longer qualifies falls back to the role's default.
- **Discipline record (added 2026-12-20): arrests and punishments.** Part of the service record, so it lives in `SoldierService`.
  - **Types are config, so the team can add more.** `Config.Shared.Discipline.Types` starts with `MPArrest`, `Strike` and `CourtMartial`. Each type sets:
    - `DisplayName`
    - who may issue it: `IssueRank` (minimum rank name) and/or `IssueUnits` (for example only the MP unit may make arrests)
    - who may close or overturn it: `OverturnRank`
    - `ExpiresAfter` (seconds, or nil for never)
    - `Fields`: the extra details the type needs, such as the charge, the sentence length, or a court martial's verdict and sentence
  - **Case:** each arrest or punishment is one case with its own id:
    ```lua
    {
    	Id = "<GUID>", Type = "MPArrest", On = os.time(),
    	By = 12345, ByName = "Name", ByRank = "Sergeant", Reason = "...",
    	Details = { Charge = "...", Sentence = 600 },
    	Status = "Active", ExpiresOn = nil,
    }
    ```
    `Status` is `Active`, `Served`, `Expired` or `Overturned`.
  - **Every case is kept forever, in the `ServiceHistory` store.** Opening a case adds a `DisciplineIssued` entry with the whole case. Each later change adds its own entry (`DisciplineServed`, `DisciplineOverturned`, ...) with the case id, who did it and why. Old entries are never edited, so the record shows the full story.
  - **The profile keeps only what the game needs right now:** `Discipline = {Active = {[CaseId] = {Type, On, ExpiresOn}}, Counts = {[Type] = Number}}`. A player under arrest is caught on join without reading the history store. Cases leave `Active` when served, expired or overturned. `Counts` holds lifetime totals for each type.
  - **MP arrests and jail (decided 2026-12-20):**
    - The MP picks the crime from a set list, `Config.Shared.Discipline.Crimes`, where each crime has a fixed jail time: `{DisplayName = "Desertion", JailTime = 900}`. The MP can't type a different sentence, so the same crime always gets the same time. The team adds and edits crimes in config.
    - **Starting list (decided 2026-12-20):**

      | Crime id | Display name | Jail time |
      |---|---|---|
      | `PublicDisruption` | Public Disruption | 1 minute (`JailTime = 60`) |
    - Several charges at once add up their jail times, capped at `Config.Shared.Discipline.MaxJailTime`.
    - **Every jailing is recorded.** Arresting a player opens an `MPArrest` case with `Details = {Crimes = {"Desertion", ...}, JailTime = 900}` and adds a `DisciplineIssued` entry. Release adds `DisciplineServed`, or `DisciplineOverturned` if an officer releases them early.
    - The jailed player is moved to a cell found by tag (`JailCell`, rule 10), and is kept there until release; the client shows the time left.
    - The arrest stays in `Discipline.Active` until served, so a player who leaves and rejoins goes back to the cell.
    - **Jail time only counts down in game (decided 2026-12-20).** Leaving doesn't shorten a sentence. The arrest's `Active` entry holds `TimeLeft` (seconds). `SoldierService` lowers it while the player is in the game and saves it when they leave, through `PlayerDataManager:WhenReleasing`, so the profile is saved with the right time. Release happens when `TimeLeft` reaches 0.
  - **Strikes expire after a week (decided 2026-12-20).**
    - `Strike.ExpiresAfter = 7 * DAY` in config, so the team can change it later without touching code.
    - The week is real time, so it keeps running while the player is offline; this differs from jail time.
    - A strike's `ExpiresOn` is set when it is issued. When `SoldierService` loads the record, and every few minutes in game, it moves expired strikes out of `Discipline.Active` and adds a `DisciplineExpired` history entry.
    - The expired strike stays in the history forever and in the lifetime `Counts`. "Active strikes" means the ones still in `Active`.
    - Changing `ExpiresAfter` only affects strikes issued afterwards; existing strikes keep the `ExpiresOn` they were given.
  - **Court martials are recorded, and their sentences are carried out by hand (decided 2026-12-20).**
    - A sentence can be any mix of demotion, discharge and jail time. The case records it:
      ```lua
      Details = { Verdict = "Guilty", Sentence = { DemoteTo = "Corporal", Discharge = false, JailTime = 1800 } }
      ```
      `DemoteTo` is a rank name (`None` in Cmdr for no demotion), and `Verdict` is `Guilty` or `NotGuilty`.
    - **The game changes nothing on its own.** Staff carry out each part by hand:
      - demotion and discharge in the Roblox group
      - discharge in the record with `SoldierService:Discharge`
      - jail through the normal jail system
    - Each part is logged as staff carry it out (`CourtMartialDemoted`, `CourtMartialDischarged`, `CourtMartialJailed`, with the case id), so the record shows what was ordered and what was done.
    - The case stays `Active` until every part of the sentence is logged, then becomes `Served`. A `NotGuilty` verdict closes it straight away.
    - No Open Cloud group write key is needed.
  - **Who issues what (decided 2026-12-20):**
    - **Strikes and court martials:** **Headquarters**, which means general grade officers and above in the main group: **`BrigadierGeneral` or higher**, which includes `WarDepartment` and above. Set as `IssueRank = "BrigadierGeneral"`. Headquarters is not a separate group.
    - **MP arrests:** members of the **MP group, `706148157`** ("United States MiIitary Police 1940s"): `IssueUnits = {"MilitaryPolice"}`, with `Config.Units.MilitaryPolice.GroupId = 706148157`. For now any member of that group can arrest; a minimum MP rank can be added to the config later.
    - **Overturning and viewing, every type:** Headquarters and MPs. `OverturnRank = "BrigadierGeneral"` with `OverturnUnits = {"MilitaryPolice"}`, and `ViewRank = "BrigadierGeneral"` with `ViewUnits = {"MilitaryPolice"}`. Meeting either the rank or the unit is enough. This means MPs can also overturn strikes and court martials issued by Headquarters; this is set per type in config, so it can be narrowed later.
    - Nobody can overturn a case against themself.
  - **Rules:** nobody can discipline themself; the server checks the issuer's rank or unit for that type; free-text reasons and details are length-limited and passed through `TextService` filtering before they are saved or shown.
  - **Who can see it:** the player sees their own record. Headquarters (`BrigadierGeneral` and above) and MPs see other players' records, set by `ViewRank` / `ViewUnits` in the config.
- **Admin:** bans (warnings are now a discipline type, such as `Strike`), plus `SchemaVersion` inside the `Soldier` record. Migrations run in `SoldierService`, not in `PlayerDataManager.Signatures`.

### Systems
- **Cmdr** is the admin tool, added to the place by hand. It is used to give or take awards and badges (stripes are earned, not given); open, close and overturn discipline cases (arrests, strikes, court martials); log attendance and courses; adjust pay; and view a player's record. Every command calls a `SoldierService` method, which checks the caller's rank or unit on the server and adds a history entry with the caller's UserId, name and rank.
- **`SoldierService`** (server) and **`ServiceRecordController`** (client) follow the Mince conventions in AGENTS.md: `GetState` and `GetEvent`, no yielding in `Setup`, and UI built from `InterfaceHandler` elements.
- New Config tables: `Ranks`, `Units` (with `Branch`), `Specialties`, `Badges`, `Courses`, `Pay`, `Loadouts`, `Discipline`. `Awards` already exists and is extended.

## Decisions still open
1. ~~Service stripes~~: **decided, earned over time, one per 6 months** (see "Saved").
2. ~~Award storage format~~: **decided, the prototype's list of grants with date, awarder name, UserId and rank, and reason** (see "Saved").
3. ~~History format and length~~: **decided, every entry kept in a separate paged `ServiceHistory` DataStore** (see "Saved").
4. ~~Pay interval~~: **decided, every 7 minutes in game.** Base pay from the 1943 Army chart, one month per payday. Jailed players are not paid. `GeneralOfTheArmy` and `WarDepartment` and above get General's pay. Still open: bonuses.
5. ~~Branch rank-number blocks~~: **decided, Army only for now.** Changed 2026-12-20: the branch now comes from the player's main unit (`Config.Units[...].Branch`), not rank blocks, and `Config.Branches` is removed.
6. **Does the `GroupReadKey` secret exist** in Creator Hub with the `group:read` scope? A playtest that opens an ID card shows it: it shows a join date, or warns "Could not load the group join date".
   - **Studio playtest, 2026-12-20:** `HttpService.HttpEnabled` is on, but `HttpService:GetSecret("GroupReadKey")` failed with "Can't find secret with given key", so join dates fall back to the year only in Studio. This doesn't settle whether the Creator Hub secret exists: Studio playtests don't read Creator Hub secrets the same way live servers do, and Studio needs its own local copy of the secret for testing. Still open: check in a live server (open an ID card and look for the warning in the server log), and add a local Studio copy of the secret if join dates should work in playtests.
7. **What each discipline type does in game.** For example:
   - ~~Does an MP arrest send the player to a cell?~~ **Decided: yes, for the crime's set jail time** (see "Discipline record"). Jail time counts down only in game. Starting crime list: Public Disruption, 1 minute; more are added in config.
   - ~~Do strikes expire?~~ **Decided: after one week, set in config.** Still open: does reaching a number of active strikes trigger anything? Nothing does for now.
   - ~~What can a court martial result in?~~ **Decided: any mix of demotion, discharge and jail time, carried out by hand and logged.**
   - ~~Who issues strikes and court martials?~~ **Decided: Headquarters (`BrigadierGeneral` and above); MP arrests by the MP group `706148157`.** Overturning and viewing: Headquarters and MPs.

## Next steps
1. Settle the open decisions above with the user.
2. Raise the two main-system problems with the owner of `PlayerDataManager`.
3. ~~Add Cmdr to the place~~: **done 2026-12-21.** Copied from On Tap Development Branch (a modified Cmdr v1.8.4) into `ServerScriptService.Modules.Cmdr`; every file was checked against On Tap's by checksum. Left out: On Tap's game commands and types, and its `vcdump` command (it uses On Tap systems). On Tap's `kick` had been edited into an unfinished `givec` command, so the stock `kick` definition was put back. Note On Tap's `Util` yields every 50 steps (`Util.Work`), so Cmdr is required in a spawned thread, never in `Setup`.
4. Build: Config tables, then the `SoldierService` changes and `ServiceRecordController`, then the Cmdr commands. Back up `SoldierService` to `ServerStorage._RemovedScripts` first, and ask before each change to the place.
   - **Done 2026-12-20: Config tables.** New modules in `ReplicatedStorage.Runtime.Config.Shared`: `Ranks` (`ByNumber`, `HeadquartersRank = 135`), `Branches` (Army 5–254), `Units` (`MilitaryPolice`, group 706148157), `Pay` (`Interval = 420`, `Scale`, `ByRank` in cents, empty `Bonuses`) and `Discipline` (`Types`, `Crimes`, `MaxReasonLength = 200`, `MaxJailTime = nil`). `Awards.ServiceStripe.SecondsEach` is now `182 * DAY`. A playtest showed every module loads on the server and the client, with no console errors, and a cross-check found every rank has pay, every rank is in the Army block, and every unit named in `Discipline` exists. Not saved or published.
   - Not added yet, because their contents aren't decided: `Badges` (badges are award entries for now), `Courses`, `Loadouts`. `Specialties` was added 2026-12-21 (see below).
   - **Done 2026-12-20: `SoldierService` rewritten** (backup in `ServerStorage._RemovedScripts.SoldierService_BeforeServiceRecord`). Every method `IDCardService` uses keeps its signature. Added:
     - **Ranks:** `LoadRanks` reads the main group and every unit group once per session (retries after 30 s if it fails); `GetGroupRank` (now `GetRank`), `GetRankInfo`, `GetMainUnit`, `GetBranch`, `IsInUnit`, `HasPermission`.
     - **History:** `RecordChange` writes `{On, Event, Id, By, ByName, ByRank, Reason, Details}` through a retrying queue that waits for DataStore budget and is flushed for up to 25 s when the server closes; `GetHistoryPage`. Clients read pages through the `GetServiceHistory` function, at most one request a second; a player can read their own history, and other players' only with the view permission of every discipline type.
     - **Awards:** grants now also save `ByName` and `ByRank`. `AddQualification` and `Discharge` take an optional officer.
     - **Discipline:** `Strike`, `Arrest`, `CourtMartial`, `LogSentencePart`, `Overturn`, `ExpireCases` (on join and every 60 s).
     - **Jail:** `UpdateJail` counts down once a second in game only, puts the player back if they get more than 25 studs from their cell, and respawns them on release. **Cells are parts or models tagged `JailCell`; none exist in the place yet**, so arrests only warn until they're added.
     - **Pay:** `UpdatePay` once a second, skipped while jailed. `AdjustPay` for staff: **assumed Headquarters only (`BrigadierGeneral` and above)**, logged with a reason, can't take the balance below zero.
     - **Free-text reasons:** optional, up to 200 characters, filtered with `TextService` (`GetNonChatStringForBroadcastAsync`), and at most one per officer per 60 s, as Roblox requires for player text others see.
     - **Playtime:** `LastKnownName`, `FirstJoinAt`, `LastJoinAt`, `Sessions` on each join.
   - **Tested in a playtest (2026-12-20):** ranks, branch, self-action refusals, strike open/expire/overturn, crime validation, arrest and in-game countdown, no pay while jailed, release, a payday at the rank's base pay, court martial validation, parts and closing, not guilty, and history entries saved to the player's store with who and when. Permission checks were bypassed for one-player testing; the real permission rules still need a two-player test (Team Test). Test data was removed afterwards. Not saved or published.
   - **Done 2026-12-20: branch moved into Units.** `Config.Branches` was moved to `ServerStorage._RemovedScripts.Branches_BeforeUnitBranch`; `MilitaryPolice` has `Branch = "Army"`. `SoldierService` gained `GetMainUnit` (highest `Priority` unit the player is in), `GetBranch` returns that unit's `Branch`, and `Service.Branch` was dropped from the template and is cleared from old saves. Backup: `SoldierService_BeforeUnitBranch`. A playtest passed: an MP member is Army and the higher-priority unit's branch wins. Then `Ranks.DefaultBranch = "Army"` and the unit `Override` flag (`MilitaryPolice` has `Override = false`) were added as the fallback for players in no unit; a second playtest passed (no unit gives Army, a unit's own branch beats the fallback, an override unit beats a higher priority, priority decides between override units, permissions unchanged). Not saved or published.
   - **Done 2026-12-21: Cmdr wired to Toccoa.**
     - `Config.Commands` (shared): who gets the console and the rank or units for each command group (`Help`, `DefaultUtil`, `DefaultDebug`, `DefaultAdmin`, `Awards`, `Discipline`, `Pay`). A group not listed can't be run.
     - **Cmdr is Headquarters only (decided 2026-12-21):** `OpenRank = "BrigadierGeneral"`, no `OpenUnits`, and every group needs `BrigadierGeneral`. MPs and lower ranks will get their own systems later (for example an MP logging tool), which call the same `SoldierService` methods; `Config.Discipline` still lets MPs arrest, so those systems need no permission change.
     - `CmdrService` (server): a `BeforeRun` hook that checks the group with `SoldierService:HasPermission`, then registers the types, default commands and Toccoa commands. Command modules sit flat in `Configuration` folders so Mince doesn't load them.
     - Commands: `giveAward`, `revokeAward`, `arrest`, `strike`, `courtMartial`, `logSentence`, `overturn`, `cases`, `adjustPay` (in dollars). Each calls the `SoldierService` method, which still makes its own checks. Case ids are shown as their first 8 characters and can be typed as any unique start. Types from config: `award` (only awards with a `GrantRank`), `awardReason`, `crimes`, `verdict`, `sentencePart`.
     - `CmdrController` (client): gives the console (F2) to players who pass `OpenRank` or `OpenUnits`, and allows client-only commands like `help`.
     - Playtest passed: the client gets 21 commands and none of the server halves; each command reaches `SoldierService`; permission checks block privates, let MPs into discipline but not pay or kick, and let rank 115 into awards but not discipline (tested with the earlier, wider config). Test data was cleared from the record afterwards. Not saved or published.
     - Not done yet: offline targets (global updates), and the `Enlist` command (`qualify` was added with the marksmanship badges).
   - **Done 2026-12-21: award assets.** `Config.Awards.Catalog` has 24 awards, each with a `Precedence`, the ribbon, badge or stripe model it shows (`Ribbon`, `Asset` or `Assets`) and an optional `MaxCount` (`GrantAward` refuses past it; time-based awards are capped when counted). Awards with a medal have `Medal = true` and `MedalAsset = "Medal_<Name>"`; no medal models exist yet. `Parachutist` has `Levels` (Basic, Senior, Master) and unit `Variants`.
     - **Devices** (oak leaf cluster, clasp, service star, battle clasp, Valor "V") are in `Config.Awards.Devices` and counted from grants by `SoldierService:GetAwardDevices`, but **switched off** (`DevicesEnabled = false`) until there are models for them.
     - Models were **copied** (the Workspace originals stay) into `ReplicatedStorage.Assets`: `Awards.Ribbons`, `Awards.ServiceStripes`, `Awards.UnitAwards` (MUC 1–3, `Badge_DUC`), `Awards.Badges`, `SpecialtyPins`, `UnitPatches`, `Ranks`.
     - New `Config.Specialties`: each specialty's enlisted and officer collar pin. Enlisted wear the US disc on the right collar and their specialty pin on the left; officers wear the officer US pin on both collars and their specialty pin on both lapels.
   - **Done 2026-12-21: uniforms, rank insignia only.** `Config.Uniforms` lists `M41`, `ClassA` and `ClassB` (Ike is still in progress), each with enlisted and officer shirt and pants; `OfficerGrades` decides the variant. `UniformService` swaps the R6 Shirt and Pants and welds the rank insignia from `ReplicatedStorage.Assets.Uniforms.<Uniform>.<Enlisted|Officer>.<Rank name>` (69 templates baked from the uniform pads in Workspace, each part with `Limb` and `Offset` attributes). The chosen uniform is saved as `Soldier.Uniform` (`SoldierService:GetUniform` / `SetUniform`); the player is redressed when their rank loads. Specialty pins, the locker UI and a Cmdr command come next.
   - **Done 2026-12-21: ranks are names** (see "Groups and ranks"). `Config.Ranks.ByNumber` became `ByName`; `Pay`, `Discipline`, `Commands` and `Awards` use names; `SoldierService` gained `GetRankFromGroupRank` (since removed) and `IsRankAtLeast`, and `GetGroupRank` became `GetRank`; the `courtMartial` command takes a rank name (`demoteRank` type, with `None`); the uniform templates were renamed. Backups in `ServerStorage._RemovedScripts._BeforeRankNames`. Playtest passed. Not saved or published.
   - **Done 2026-12-21: rank roles matched by name.** The group moved its ranks into their own section of roles (made public), and players can hold several roles, so ranks are matched by role name: `GroupRank` was removed from `Config.Ranks` and `Order` added. `SoldierService` reads role names with `GroupService` (`GetMainGroupRoles`, `GetRankFromRoles`), keeps a separate service rank for insignia and pay (`GetServiceRank`, `StaffGrade`), and sets a `Rank` player attribute that `CmdrController` reads. `IDCardService` shows the rank's display name. Checked against real members: Private, PFC, staff + T/3 (wears T/3, paid $96) and staff + General of the Army (wears GA). Backups in `ServerStorage._RemovedScripts._BeforeRoleNames` (with `SoldierService_OpenCloud`, the dropped Open Cloud version). Not saved or published.
   - **Done 2026-12-21: units.** `Config.Units` has the six units above. `SoldierService:IsStaff` added, and `GetMainUnit` returns nil for staff. `IDCardService:GetDesignation` shows the staff rank or the unit. Playtest against real members: unplaced (Placement) members of 3rd Infantry and 2nd Armored are in no unit, Regiment Staff members are in their unit with its specialty and patch, and staff have no main unit. Backups in `ServerStorage._RemovedScripts._BeforeUnits`. Not saved or published.
   - **Done 2026-12-21: uniform insignia.** `UniformService:DressPlayer` welds everything into the character's `UniformInsignia` folder, rebuilt on each redress, with spots taken from reference models placed in Studio:
     - **Unit patches** on every uniform (`Config.Uniforms.Patches`, per patch: limb, offset, size, optional officer offset).
     - **Ribbons and chest badges** on Class A, Ike and Class B (`Config.Uniforms.ChestAwards`): at most 8 ribbons, most senior first; Class A uses the combo layout, Class B full rows of 3. Two badge slots: **one badge per group** (jump wings, then CIB over EIB), the higher group on top. DUC, MUC and the General Staff ID badge (`MinRank = "BrigadierGeneral"`, nobody grants it) have fixed spots.
     - **Collar and lapel pins** on Class A and Ike (`Config.Uniforms.CollarPins`).
     - **Service stripes** on Class A and Ike only (decided 2026-12-21), **every rank, officers included** (decided 2026-12-21), lower left sleeve (`Config.Uniforms.ServiceStripes`): one model per count, lined up by its bottom edge. Only enlisted holders of a `NoServiceStripes` role (Pathfinder) go without; officer pathfinders wear the patch higher up and keep their stripes.
     - **Ike Jacket** (`Ike`, added 2026-12-21): laid out exactly like the Class A, so it borrows the Class A rank templates (`InsigniaFrom = "ClassA"`) and award layout, with pins and stripes. Enlisted shirt `133991224310220`, pants `105315268376627`; officer shirt `89687891987954`, pants `110829675611012`.
     - **Headgear** on any uniform (new `Config.Headgear`, models in `ReplicatedStorage.Assets.Headgear`): the Crusher Cap, enlisted or officer by rank.
     - Cmdr `giveAward` / `revokeAward` redress the target.
   - **Done 2026-12-21: Studio test panel** (`TestPanelService` / `TestPanelController`, Studio only): tabs for rank, unit (and unit roles), uniform, headgear, specialty, ribbons, badges, stripes and patches, plus Use group ranks, Restore record and Remove accessories (all but hair). Patch and specialty picks are session-only overrides (`UniformService.TestOverrides`); award, uniform and headgear changes go in the record and are put back on Restore or when the tester leaves.
   - **Done 2026-12-21: marksmanship badges, given by hand** (decided 2026-12-21; never automatic). Systems that help qualifiers measure or see the stats of a shooting qualification may come later and would call the same `SoldierService` methods.
     - **One grade per weapon:** a soldier can wear all three badges (Expert, Sharpshooter, Marksman), but holds each weapon at one grade only, the most senior. Saved as `Qualifications[Weapon] = {Grade, On, By, ByName, ByRank}`. A higher grade replaces the one held, and an equal or lower one is refused. `Config.Awards.Qualifications` lists the 14 weapons, `MarksmanshipGrades` the grades.
     - `SoldierService:Qualify` / `Disqualify` / `GetQualifications` replaced the prototype `AddQualification`. History events: `Qualified` (with `Grade` and `Replaced`) and `Disqualified`. The ranks are placeholders: `QualifyRank = "Captain"`, `DisqualifyRank = "LieutenantColonel"`. Cmdr: `qualify` and `disqualify`, Headquarters only like the rest.
     - **At most 6 bars worn over all the badges** (`MaxMarksmanshipBars`). The record keeps every weapon; the most senior six are worn, by grade, then by the weapon's `Order`.
     - **Layout** (`Config.Uniforms.ChestAwards.Marksmanship`, from the two models placed in Studio): left pocket, the senior badge nearest the arm, moved down while a badge is in the bottom badge slot. The General Staff ID badge moves to the right pocket while any marksmanship badge is worn (`WithMarksmanship`).
     - Models are in `ReplicatedStorage.Assets.Awards.Marksmanship`. One links mesh hangs up to 5 bars; a sixth adds `Links_1`. The Expert, Sharpshooter and Marksman bars aren't weapons, so they aren't used.
     - **Every uniform piece** in `ReplicatedStorage.Assets` has CanCollide, CanTouch, CanQuery and CastShadow off, Box collision fidelity and Performance render fidelity. Set the same on new models: the two fidelities can't be set while the game runs.
     - The test panel has a Marksman tab: + and - step each weapon through none, Marksman, Sharpshooter and Expert.
     - Playtest passed: the grade rules, rank and self-award refusals, history entries, both pocket layouts, the ID badge move, 7 held with 6 worn, and 6 bars on one badge (Class B). Not tested: one player qualifying another through Cmdr. Backups in `ServerStorage._RemovedScripts._BeforeMarksmanship`. Not saved or published.
   - Not tested yet: Class B on a character, wing backings for 101st and FSSF, Cmdr redress, medical pins (no unit has that specialty). Still to do: medals and devices, the locker UI.

## Verification
Playtest with `start_stop_play` and check `get_console_output`. Check that rank, branch, unit and specialty resolve from the groups, and that data survives leaving and rejoining. Check that the stripe count follows service time (set `EnlistedOn` back in a test profile). Give and take an award through Cmdr, both online and offline (global update), check the history entries, and check that a player without permission is refused. For the history store: add more than 100 entries to a test player and check that a second page starts, that the profile holds only the pointer, and that the record view loads pages newest first. For discipline: arrest a test player for two crimes and check the jail time is their sum (and the cap), that they're moved to the tagged cell, and that the history entry lists the crimes; leave and rejoin while the arrest is active and check they return to the cell with the same time left as when they left; then serve it and overturn a strike. Give a strike with `ExpiresAfter` shortened in a test copy of the config, and check that it leaves `Active`, stays in `Counts`, and adds a `DisciplineExpired` entry, including when the player was offline at the time. Record a guilty court martial with all three parts, log each part, and check the case only becomes `Served` after the last one; check a `NotGuilty` verdict closes at once. Check the history entries, the `Active` list and `Counts`, and that a player outside the allowed ranks or units is refused.
