---
name: containers
description: How foot lockers, chests and armories work - tags, attributes, who can open what, and the rules the team decided
metadata:
  type: project
---

Foot lockers, chests and armories are one system: `ContainerService`, `ContainerController` (lid, prompt, animation), `ContainerWindowController` (window) and `Config.Containers` (types, stock, limits).

To add one, tag its model `Footlocker`, `Chest` or `Armory`. A lid that opens is a child model named `Lid` with its pivot on the hinge. Attributes on the model change one container: `Public`, `AccessMinRank`, `AccessUnits`, `Title`, `CanStore`, `Stock`, `LidRotation`.

Rules that were decided:
- Foot lockers are private: each player who joins gets one, with their name, abbreviated rank, branch and ID on the lid. Only the owner can open it. Its contents are saved, hold up to 150 and don't count towards what the player carries. One with `Public` belongs to nobody.
- Chests and armories are shared, and some need a rank or unit.
- Shared ones hold set items that restock on a timer. Later, players will restock them with a crate: call `ContainerService:Get(Model):Restock()`.
- Containers open with E, like every other prompt. The player can't move while the window is open.
- The lid stops at 85 degrees, because further back it goes into the bed.
- The bed's prompt only shows right beside the bed and is held for a second, so nobody goes to sleep while reaching for the locker.

**Why:** answers to questions before it was built and feedback while testing.
**How to apply:** set new containers up with tags and attributes instead of new scripts, and ask before changing a rule. The window follows [[inventory-ui-style]]. The stock in the config is placeholder until the team picks real items.
