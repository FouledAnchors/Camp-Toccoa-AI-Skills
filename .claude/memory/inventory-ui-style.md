---
name: inventory-ui-style
description: StarterGui.Inventory is the style reference for all new UI; plus the inventory rules the team decided
metadata:
  type: project
---

`StarterGui.Inventory` is the style reference for all other UI, and it matches the HUD (`StarterGui.MainPriority`). Look at both in Studio before building or restyling any UI:
- Boxes are the same near-black blue as the HUD's input keys (15, 20, 30), at about 0.3 transparency, with a thin, faint dark edge (56, 62, 76) at 0.5. Only a window's outside and the HUD's boxes have that edge: nothing inside a window does, and empty slots show as a faint lighter fill instead. The input keys keep their own white edge; don't restyle them.
- The header and the item boxes in the list are solid green (56, 84, 54). Panels, slots and the hotbar stay dark.
- Every box has the same corners: `UICorner.CornerRadius = UDim.new(0, 8)` on windows, panels, lists, rows, inputs and buttons. A window's header is rounded only at the top: 8 pixels there, and `BottomLeftRadius` and `BottomRightRadius` at `UDim.new(0, 0)` (set them after `CornerRadius`), so it sits flat on the window below it. Never use Scale for a corner: it is a share of the box's shorter side, so the same number is a small curve on a button and a huge one on a full-page list. Exceptions: the small X buttons keep 4 pixels, the HUD's input keys keep their own, and round things (bars, knobs) use `UDim.new(1, 0)`. The inventory, container and typewriter windows follow this. Some older UI, such as the HUD, still has other corners, so don't copy those.
- Text is white Gotham, bold for titles and names. Sizes are in Scale so it fits every screen.
- Hovering an item gives it a white outline and makes it shrink, then grow. The size change is on an inner `Body` frame, so the items around it don't move.
- Keep visual noise low: no key numbers on the inventory's slots, no weight on each item, only the total. The HUD hotbar keeps its key numbers.

Inventory rules that were decided:
- Weapons are always on keys 1, 2 and 3. The 6 hotbar places are on 4 to 9, and on 1 to 6 only while no weapon is carried.
- The weight limit counts everything carried. Uniform items aren't inventory items and weigh nothing.
- Items are saved and kept on death, unless the item's config has `DropOnDeath`.
- Dropped items can be picked up by anyone and vanish after 10 minutes.
- Any handheld item can be a Third item: give it `Slots` in its config.
- Being heavy doesn't slow the player down yet.

**Why:** the look and the low noise are feedback on earlier versions: the first showed numbers everywhere, and an all-grey one was turned down because the header and item boxes should be green, and the greys were then darkened to match the input keys. The rules came with the request for the inventory or were answers to questions before it was built.
**How to apply:** keep new items and UI to these rules, and ask before changing one. The numbers are in `Config.InventorySettings`.
