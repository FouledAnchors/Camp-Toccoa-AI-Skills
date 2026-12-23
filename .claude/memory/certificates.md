---
name: certificates
description: How award certificates work - typewriter, signing, holding, handing over and mailing - and the rules the team decided
metadata:
  type: project
---

An officer types an award at a typewriter, signs it and gets a certificate. The soldier earns the award only when that certificate is handed to them in person or turned in at a mail room.

**Tags:** `Typewriter` (attributes `AccessMinRank` and `AccessUnits` limit it further), `MailRoom` (any part becomes a drop-off), `CertificatePaper` (the Tool).

**Where things are**
- `TypewriterService` / `TypewriterController` / `TypewriterWindowController`: drafts. Types are listed in `Config.Shared.Documents`; only Award exists.
- `CertificateService`: signing, hand over, mail, tear up. `CertificatePaperService`: turning it around. `CertificateController`: the pose, the prompts and the reader.
- `SoldierService:GrantCertificate` grants it. The wording is the `Certificate` table of each award in `Config.Shared.Awards`.
- The design is `StarterGui.Certificate.Main.Container`. The held paper, the reader and the draft are copies of it, so change it only there. Put controls beside it in `Main`, not inside it.

**Rules that were decided**
- Every award with a `GrantRank` can be typed, for offline players too. The date is the real date.
- Only the named soldier can receive it, and officers can't award themselves. The test panel can add awards in Studio only.
- Awards are only for members of the main group (`Config.Shared.Ranks.GroupID`), however they're given. `SoldierService:CanReceiveAward` checks it, as of when the soldier joined the server.
- Certificates can go in the owner's foot locker. They can't be dropped or put in a shared chest.
- It is held out in front with both hands, 1.6 x 0.978 studs and 0.004 thick. A bigger one was tried and turned down.
- Clicking anywhere turns it around to show people. Read (R) and Turn Around (LMB) are stacked on the paper, with keys as big as the ones in the bottom right, which has them too. Only the holder sees that stack. On touch, tap it.
- Only the people it faces can read it: the holder, or once it's turned around, anyone in front of them (E) and not the holder. Turning it never closes it for someone already reading.
- The reader has an X and a trash button in the certificate's top right corner, no buttons below. The trash button must be pressed twice. A delivered certificate can't be torn up.
- Anything locked (typewriters, containers, doors) shows its prompt gray with a red "Locked": set `IsLocked` on the ProximityPrompt. It can still be pressed, so its owner has to refuse and say why.

**Not built:** the mail room and the mailbox window that shows `Soldier.Mail`. Until then a mailed soldier gets the award but can't see that paper.

**Pitfalls**
- Copies of the certificate need `ZIndexBehavior = Sibling` on their gui, or the ribbon and icons are hidden.
- A prompt inside a solid part is blocked by that part. Put its attachment on top.
- Never leave a ProximityPrompt's key at `Unknown`: every mouse button counts as that, so it takes the right button from the camera. Set the `BindName` attribute to show another key, and `IsSmall` for the small one-line look.
- Anything a player types that others can see goes through `SoldierService:FilterReason` on the server: filtered, and one a minute per player for all of them together, which Roblox requires. Never show the text if filtering fails.
- Saved text has to be filtered again before it's shown: `SoldierService:FilterSaved`, once in each server. Certificates do it (`InventoryService:ShowData`). Service history, case reasons and `Soldier.Mail` have no window yet, so whoever builds one has to do it there.

**Why:** answers to questions before it was built and feedback while testing.
**How to apply:** set new typewriters and mail rooms up with tags, and ask before changing a rule. Windows follow [[inventory-ui-style]]; storage follows [[containers]].
