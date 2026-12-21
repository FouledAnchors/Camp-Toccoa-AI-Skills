---
name: embroidery-patch-skill
description: Makes low-poly, game-ready uniform insignia for Roblox with Blender from the command line - embroidered sleeve ranks, ribbon bars, service stripes, shoulder patches, name tapes and tabs, plus metal badges and collar pins such as jump wings, marksmanship badges and qualification bars, infantry badges, unit citations, branch insignia, U.S. letters, enlisted collar discs and enamel ID badges - with colour, normal, roughness and metalness maps baked onto one shared sheet. Use it whenever the user wants a patch, rank, chevron, ribbon, medal bar, service or overseas stripe, unit insignia, wing oval, metal badge, collar pin, collar disc, lapel pin or anything that should look embroidered or woven, wants to add a rank, ribbon or variant to an existing set, or wants those textures, colours or sizes changed, even if they only paste reference images and say "now do these".
---

# Embroidery Patch Skill

Turns reference art into separate low-poly meshes that share one texture sheet. Stitching is computed as a height field, so the normal map, the colour shading and the thread direction all agree. That is what makes it read as embroidery; a photo or flat colour with noise on top does not.

## Pick a starting point

| Template | Good for | Default result |
|---|---|---|
| `templates/shoulder-patches` | Division and unit patches, tabs, scrolls, anything in several colours or with lettering: redrawn from photos, then stitched in satin, tatami and felt | 10 patches (101st and Airborne tab, 3rd Infantry, 2nd Armored, SHAEF, OSS, Pathfinder, 3rd Ranger scroll, First Special Service Force, Kiska), 512 sheet, 10-160 tris each, nested in quarter turns |
| `templates/rank-patches` | Two-colour art traced from a clean transparent PNG, such as chevrons | 10 ranks, 1024 sheet, 58-76 tris each, twill ground, merrowed edge, satin outline and fill |
| `templates/ribbons` | Woven ribbon bars, anything made of vertical stripes | 15 ribbons, 512 sheet, 26 tris each, top and bottom bevels |
| `templates/service-stripes` | Rectangular felt patches with satin bars, name tapes | 1-6 bars, 512 sheet, 10 tris each |
| `templates/badges` | Metal badges, enamel, framed ribbon, and cloth and metal mixed on one sheet | 11 pieces (3 Meritorious Unit patches, Presidential Unit Citation, Combat and Expert Infantryman Badges, 3 jump wings, 2 wing ovals), 512 sheet, 10-378 tris each, adds a Metalness map |
| `templates/pins` | Collar pins, branch insignia, collar discs, enamel badges: shapes redrawn from photos, rotated and nested to fill the sheet | 12 pins (7 officer and staff, 5 enlisted discs that reuse the officer devices), 512 sheet, 85-1022 tris each, Metalness map, no bake |
| `templates/marksmanship` | Marksmanship badges with hanging category bars, eyelets and chain links; any silver badge with an oxidised finish or bars with raised lettering | Marksman, Sharpshooter, Expert, 17 bars, 5 combined link meshes (1 to 5 bars), 512 sheet, 72-409 tris a badge, 62 a bar, 24 per row of links, Metalness map, no bake |

`refs/` holds the art a template was made from (service stripes and marksmanship need none), so a set can be rebuilt or extended.

## Workflow

1. **Look at every reference image at full size**, and read the stripe or shape layout from pixels rather than by eye.
2. **Find the size.** If the user names a guide part, read its `Size` in Roblox Studio (read-only) and match it exactly. Otherwise use real-world size at about **0.00522 studs per mm**, the scale the existing ranks and ribbons share. Keep widths and spacing from the references.
3. **Copy the closest template** to `<Name>/source` in the user's project and edit the copy. Leave the templates alone so the next job starts from a known-good version.
4. **Run it** (about 1-3 minutes; run it in the background if it may take longer):
   ```
   python <skill>/scripts/run.py <Name>/source --out <Name> --work <scratch>/<name> --install
   ```
   `--install` puts missing Python packages in the work folder only. `--from N` restarts at a step: after a palette change only the compose step onwards is needed. Set `BLENDER` if Blender isn't found. Tested with 4.2.
5. **Look at the previews and the colour and normal sheets.** `check.py` runs at the end and only proves the geometry and file sizes are sound; it can't tell whether the cloth looks right.
6. **Report** tris per piece, sheet size, anything left out, and anything untested, such as the Studio import.

Output is always `meshes/` (one FBX per piece, centred pivot, plus `*_All.fbx`), `textures/` (`Color`, `Normal`, `Roughness`, and `Metalness` for badges and pins), `previews/` and `source/`.

## What the user has settled on

Follow these unless the request says otherwise:

- All pieces of a set share one sheet and one material, at the size asked for (1024 for ranks, 512 for the rest).
- Every piece is its own mesh, so sets can be mixed and rearranged in game.
- Previews are flat and straight-on. Meshes stay slightly 3D with a real bevel.
- Tris as low as the shape allows. 500-700 is a ceiling, not a target.
- Bake in Blender. Substance Painter's command line stalled on this machine and can't create layers, so don't go back to it unasked. Never close a Painter, Blender or Studio window the user has open.

## Common edits

**Add or change a ribbon** (`ribbon_common.py`, `1_weave_sheet.py`): append to `NAMES`, put `<name>.png` in `refs/` (112x31 like the rest) and add its stripe edges to `EDGE` in 112-px units. `M(...)` mirrors edges about the centre; write asymmetric ones as a plain list. Colours are sampled from the art. A ribbon with no `EDGE` entry is treated as a smooth gradient, like the WW1 Victory Medal. Add it to `R` in `4_preview.py` too, or it is left out of the rack preview. The sheet has 16 slots and 15 are used; more need a new layout in `slot()`.

**Add or change a rank** (`1_stitch_sheet.py`): art is a transparent PNG, light thread on a dark ground, in `refs/<RANK>.png`. Add it to `SRC` and to a column in `COLS`; the script stops if a column no longer fits. `msgt()` shows how to draw a missing rank from a related one. Add it to `order` in `5_preview.py`. Colours live in `PAL` in `4_compose.py`, where each entry makes its own Color sheet.

**Change stripes** (`stripe_common.py`): bar size, spacing and patch width are in mm. `origin()` packs the sheet in pairs (6+1, 5+2, 4+3). Colours are `PAL` in `3_compose.py`.

**Add or change a badge** (`badges/1_relief_sheet.py`): `PLACE` gives each piece its sheet position, px width and real width in mm; the script stops if two pieces overlap. Write a function that returns relief, colour, metalness and roughness plus a mask, and call it in the main loop. `muc()` and `oval()` are cloth, `bar()` is enamel with a metal rim, `wings()` is metal traced from art, and `puc()` is ribbon in a raised frame. Outlines and see-through holes are traced from the mask. Add the piece to `POS` in `4_preview.py`. Quad corners and star positions in the script are measured on the supplied art, so measure again if the art changes.

**Add or change a pin** (`pins/pins.py`): each pin is one function on a `Pin` canvas whose coordinates are pixels of its reference photo, so read points straight off the photo. Set relief `p.h`, finish with `p.paint(mask, colour, metal, rough)`, set `p.mask`, and list any part that should stand up as real geometry in `p.layers`. Register it in `PINS` as (function, real width in mm, share of the sheet). For an enlisted version add a line to `ENLISTED` (device, device width / disc width): it puts the device on the shared disc and costs no sheet space. Changing the list, a size or a share triggers a new nesting search of about 4 minutes, so run it in the background; otherwise `layout.json` is reused. Changing only an outline reuses it too, and the script stops if pins then touch: delete `layout.json` to search again. Give a new pin a spot in `POS` in `2_build_meshes.py` for a tidy preview.

**Add or change a shoulder patch** (`shoulder-patches/patches.py`): each patch is one function on a `Patch` canvas whose coordinates are pixels of its reference photo. Call `p.outline(...)` first, then stitch from the bottom up: `fill` or `felt` for the ground, `satin` for solid shapes, `strokes` for lettering, outlines, feathers and flames (a path, or a path with widths along it), and `border` for the overlocked edge. `mirror` and `curve` keep outlines symmetrical and smooth. Register it in `PATCHES` as (function, real width in mm, relative width on the sheet). Changing the list, a size or a share triggers a new layout search of about 3 minutes, so run it in the background; otherwise `layout.json` is reused. If the script stops on an overlap after an outline change, delete `layout.json` in both the source and work folders. Give a new patch a spot in `POS` in `4_preview.py`; without one it goes in a row underneath.

**Add or change a marksmanship bar or badge** (`marksmanship/marks.py`): add a line to `BARS` for a new category; the sheet has 24 slots and 17 are used, and long names are narrowed to fit. Letters are single-line strokes in `F`, so add any that is missing (there is no J, Q, V, Z or digit). Shapes are in mm. `EYE_*` and `LINK_*` set the eyelets and links shared by every piece. `EPS` in `1_relief_sheet.py` trades Expert wreath detail for tris. Links are combined: `Links_N` is one mesh holding both sides of every row for a badge with N bars, so use one per badge and swap it when the bar count changes; `MAX_BARS` sets how many are made. The build writes `meshes/hang.json` with the stud offsets for the bars and each link mesh under each badge. Links are six-sided and smooth shaded with the three cloth-facing sides left out; add them back if a link will swing.

**New kind of patch:** keep the same steps and swap the stitch function. Update `steps.json` if you rename or add a script.

## Making cloth look right

- **Draw art as vectors.** Enlarging small reference art blurs it; use edges and polygons at 4x and shrink at the end.
- **Letters are satin strokes, not fonts or traces.** Follow each letter's centre line. Strokes need about 2.5 px on the sheet to stay readable, so give patches with small lettering a bigger share.
- **Keep lettering clear of the border.** Check the first and last letter against the border's inner edge, especially where the outline tapers, and narrow or move the word if it touches.
- **Straighten what is straight on the real thing.** Old patches are photographed warped. Build barrels, bars and blades from an axis with parallel sides, and mirror symmetrical shapes, or they look droopy.
- **Offset fill rows can look like bricks.** Keep the thread-end notches faint, or line them up (`step=0`) where the photo shows ribs.
- **Thread pitch:** about 2.7-4 px on the final sheet. Finer turns to mush or moire.
- **Match the stitch to the area:** satin (threads square to the edge) for borders and bars, tatami (offset rows) for large fills, round ribs for ribbon.
- **Keep randomness small and clipped.** Unclipped noise gives stray bright threads and brick-like blocks. Small per-thread length and tone changes look handmade.
- **Felt and wool need low relief.** Many fine fibres with little height; strong height looks like cracked leather.
- **Sink the cloth** slightly and darken it where stitching meets it.
- **Spare sheet space can go to one axis.** Extra px along the stripes or threads is fine if the mesh proportions stay true.
- **Flat front normals, rounded bevel normals.** Smooth-shading the whole piece puts gradients across the face.

## Making metal look right

- **Metalness is all or nothing:** 1 for bare metal, 0 for enamel, ribbon and thread. Soft values look like dirty plastic.
- **Don't copy a photo's shading into the colour.** Its reflections are baked lighting and fight the game's. Keep the base colour near flat silver or gold, and use the photo only to find the dark cut lines, for relief and a little tarnish.
- **Draw simple shapes yourself.** Facets on a star or a plain rim come out crisper as geometry than as a trace.
- **Model real openings as holes.** Wings are worn over an oval, so the cloth has to show through. Fill pinholes that are too small to matter.
- **Bake with a cage straight above the mesh** (`use_cage`, see `badges/2_build_and_bake.py`). With plain cage extrusion, rays lean outwards at the edges and pick up the badge next door on the sheet, which shows as bright specks along a rim.
- **Leave out what isn't the insignia.** Clutch backings, hands and backdrops show up in product photos, often in the same gold. Threshold when the background is plain; trace a polygon from an enlarged, gridded crop when it isn't. Automatic cutouts keep the backings and lose the edges.
- **Redraw the simple parts, trace only the ornate ones.** Stars, letters, enamel cells, shields, rivets and seams are crisper as vectors. Use a photo's local contrast (`detail()`) only for feathers, locks and scales, and keep it under about 0.8 px of relief or gold glitters.
- **Glare hides detail.** If one half of a symmetrical pin is blown out, mirror the clean half.
- **Spend the sheet well.** Nest real silhouettes rather than boxes, try rotations, and reuse anything that repeats. Keep straight letters at 0 or 90 degrees, because thin bevels turn ropey at other angles.
- **Flat-shaded pieces need no bake.** When every normal points forward, the normal map comes straight from the relief (`pins/1_relief_sheet.py`), with no stray rays.
- **Give the preview something to reflect.** A flat world colour makes metal look grey.

## Roblox import

Normal maps are OpenGL, which is what `SurfaceAppearance` expects. Reuse one `SurfaceAppearance` across the set. Ribbons, stripes, badges, pins and shoulder patches are modelled in studs; ranks are modelled in metres (7.9 cm wide, about 0.41 studs in game), so check `MeshPart.Size` after import. Metal reflects its surroundings, so judge it under the game's lighting. Meshes have no back face because they sit on cloth. Ask before changing the place: it is shared.
