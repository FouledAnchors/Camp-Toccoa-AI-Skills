---
name: inventory-ui-style
description: StarterGui.Inventory is the style reference for all new UI; plus the inventory rules the team decided
metadata:
  type: project
---

`StarterGui.Inventory` is the style reference for all other UI. Look at it in Studio before building or restyling any UI: see-through black panels, a green header (56, 84, 54) with a white bold Gotham title, thin grey strokes, rounded corners, and sizes in Scale so it fits every screen.

Inventory rules that were decided:
- Weapons are always on keys 1, 2 and 3. The 6 hotbar places are on 4 to 9, and on 1 to 6 only while no weapon is carried.
- The weight limit counts everything carried. Uniform items aren't inventory items and weigh nothing.
- Items are saved and kept on death, unless the item's config has `DropOnDeath`.
- Dropped items can be picked up by anyone and vanish after 5 minutes.
- Any handheld item can be a Third item: give it `Slots` in its config.
- Being heavy doesn't slow the player down yet.

**Why:** the first two came with the request for the inventory, the rest were answers to questions before it was built.
**How to apply:** keep new items and UI to these rules, and ask before changing one. The numbers are in `Config.InventorySettings`.
