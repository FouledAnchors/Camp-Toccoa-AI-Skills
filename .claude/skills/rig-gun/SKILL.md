---
name: rig-gun
description: Turns a gun model into a working gun in Camp Toccoa - sets up the Tool, the muzzle, sight and shell points, re-uploads its animations to the group, writes its Config.Guns entry, lines up the iron sights, and matches the reload animation to the reload sound. Use it whenever the user wants a gun rigged, added, made to work or brought over from another place (such as Vietnam War Roleplay), wants sights centred or the eye moved while aiming, or wants a reload to fit its sound, even if they only say "do this one next".
---

# Rig a gun

A gun is a Tool with the tag `Gun`, an entry in `Config.Guns` and an item in `Config.Inventory`, all under the same key (`M1A1Thompson`). The code is shared by every gun, so a new one normally needs no script changes beyond Config. `M1Garand` and `M1A1Thompson` in `ReplicatedStorage.Assets.Tools` are the finished examples: compare with them whenever something is unclear. The header of `Config.Guns` explains every field.

Follow the rules in `AGENTS.md`. Work on a **clone** of the user's model and leave the original where it is.

## 1. Look at the source

The user usually has the model selected. Read `game:GetService("Selection"):Get()` in every connected Studio, because it is often selected in another place. If so, get the same model into Toccoa first (ask the user to paste it if it isn't there).

List its parts, Motor6Ds with C0 and C1, attachments, sounds, scripts and animations. Read any script inside it before keeping or copying anything from it.

Check that `Config.Inventory` has the item, and `Config.Ammunition` its ammo with a box item. There may be a placeholder Tool with the same key: copy it to a `_Before<Change>` folder in `ServerStorage._RemovedScripts` before replacing it.

## 2. Build the Tool

```
<Key>            Tool, tag "Gun", RequiresHandle = false, CanBeDropped = false
  HANDLE         Part, with a Motor6D "Model" to Model
  Model          MeshPart, with a Motor6D to each moving or separate part
    Muzzle       Attachment at the end of the barrel, looking the way it shoots
    Sight        Attachment at the rear sight, looking at the front sight (step 5)
    Shell        Attachment at the ejection port, looking the way cases fly out
  Mag, Bolt ...  Parts, direct children of the Tool, with the names the animations use
  Animations     Folder: Idle, FireIdle, Aim, Fire, AimFire, Reload, Run (and Bolt for a bolt action)
```

- Keep the names and the C0 and C1 of the Motor6Ds, or the animations won't fit.
- `Animations` has to be a Folder. Some source guns have an Animation instance with that name.
- Every part: CanCollide, CanTouch and CanQuery off, Massless on, Anchored off.
- Remove the source's own scripts, config modules, sounds, lights, particle emitters, tags and attributes. Flash, smoke, tracers, cases and sounds come from the shared system.
- Don't add a joint from the character to HANDLE. `GunService` makes it (Torso to HANDLE, a Motor6D named `HANDLE`) when the gun is equipped.
- Attachments are in Model's space, and meshes differ in which way they face. On the Garand and the Thompson the barrel points to **-X**. Work it out for each model; don't assume it.

## 3. Animations

Animations only play in the game if the group that owns it (4576377) owns them. Re-upload each one from Edit mode:

```lua
local Sequence = game:GetService("KeyframeSequenceProvider"):GetKeyframeSequenceAsync(OldId)
local Content = game:GetService("AssetService"):CreatePlatformContentAsync(Sequence, Enum.AssetType.Animation, {
	Name = "Thompson Reload", Description = "", CreatorId = 4576377, CreatorType = Enum.AssetCreatorType.Group,
})
local NewId = Content.Uri:match("rbxassetid://(%d+)") -- The Uri also has a version. It errors when it fails
```

Uploading makes permanent assets in the group, so only do it for animations the user asked for and may use. Upload each one once and note the ids.

Before uploading **Reload**, look at its keyframes and:
- write down when the magazine leaves, when the new one is in, and when the bolt slams shut (Mag's and Bolt's poses);
- add a `KeyframeMarker` named `BoltSlam` where the bolt shuts. The camera kicks there.

Read HANDLE's pose in the **Aim** animation: that is `AimPose` in the config.

## 4. Config

Add an entry to `Config.Guns` (move it out of the "no model yet" list) with `Type`, `Ammo`, `Magazine`, `ReloadTime`, `ReloadTiming`, `HipOffset`, `AimPose`, `EyeDistance`, `RunGroundSpeed` and `Sounds`. Start from the Garand's `HipOffset`, `EyeDistance` and `RunGroundSpeed`. `Type` fills in the rate of fire, recoil, spread and FOV from `Config.GunTypes`; only override what is different.

- `BoltTravel` is for guns whose bolt stays open when empty, with the clip popping out (the Garand). It needs a `Mag` part and Motor6Ds to `Mag`, `Bolt` and `Operating Rod`. Leave it out otherwise.
- Add the fire and reload sounds to the `Guns` collection in `Config.Sounds`. Check that each one loads in this place, and tell the user when a sound looks taken from another game.

## 5. Line up the sights

While aiming, the camera sits `EyeDistance` behind `Sight` and looks along it. So `Sight` decides both where the eye is and what is in the centre of the screen. Start with the attachment in the middle of the peep hole (or notch), looking at the **tip** of the front post:

```lua
Sight.CFrame = CFrame.lookAt(RearHole, FrontTip, Vector3.yAxis)
```

Then measure it, because guesses from the mesh are off by a few hundredths and that shows:

1. Playtest, force first person, hold right click and take a screenshot.
2. Crop about 100 pixels around the centre and enlarge it 10 times. Find the pixel of the hole's centre and of the post's tip. Both should be in the centre of the screen.
3. Turn each error into studs: `Studs = Pixels / F * Distance`, with `F = ViewportHeight / 2 / tan(FOV / 2)` using the FOV while aiming. `Distance` is `EyeDistance` for the hole, and `EyeDistance` plus the distance between the sights for the tip.
4. Move `RearHole` and `FrontTip` by those amounts towards where they really are, set `Sight` again, and take another screenshot.

If the tip is above the centre of the hole, the eye is too high.

## 6. Match the reload to its sound

The user wants the hands to follow the reload sound, not the other way round.

1. In a **Client playtest**, play the sound and record `PlaybackLoudness` against `TimePosition` each frame. It is always 0 in Edit mode.
2. Find the peaks for magazine out, magazine in and bolt.
3. Write `ReloadTiming` as `{ Seconds, Share }` pairs, where Share is the keyframe time from step 3 divided by the animation's length. Start at `{ 0, 0 }` and end at `{ ReloadTime, 1 }`.
4. Leave about 0.3 seconds after the bolt. A sound can start late the first time, and the server ends the reload at `ReloadTime`, which would cut the bolt off.

The Thompson: magazine out at 0.15 s, in at 1.56 s, bolt at 2.12 s, `ReloadTime = 2.45`.

## 7. Test

In a playtest, with the gun and its ammo box from the test panel's Items tab:

- first person: hip, aiming, reload, firing on every fire mode;
- third person: raised, lowered (B), sprinting, crouched, prone and crawling;
- the magazine and bolt move, at the times of the sound (log the `Transform` of their Motor6Ds);
- the rounds go down by what was fired, and the reload takes them from the box;
- dying with it: it stays in the hand and does nothing, and it works again after respawning;
- no new errors on the client or the server.

What another player sees can't be checked alone. Say so and ask for a test with two people.

## Pitfalls

- **A script open in an editor keeps its own copy.** Setting `Script.Source` then looks right in Edit, but the playtest uses the editor's old text. Change scripts with `multi_edit` or `ScriptEditorService:UpdateSourceAsync`, and check with `GetEditorSource`.
- Playtests in Studio save real player data. Give back what you took from the test panel, and tell the user what you left or used up.
- The user may be playing in the same playtest. Log key presses before calling something a bug.
- `require` from `execute_luau` gives a separate copy of a module, so it can't see the running game's state. Look at instances and attributes instead.
- Sounds aren't ready during `Setup()`. Get them the first time they're needed.
