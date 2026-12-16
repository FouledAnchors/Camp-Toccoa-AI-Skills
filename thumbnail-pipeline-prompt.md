# Roblox thumbnail render pipeline: setup prompt

**Before you start**
1. Install Claude Code and connect it to Roblox Studio through the Studio MCP server.
2. Install Python 3, then run `pip install pillow`.
3. Open your place in Studio. Use a copy of the place if others work in it.
4. Keep the Studio window visible. Screen captures go black or stall when the viewport is not drawing.
5. If you were also sent `post.py`, put it in your output folder and mention it.
6. Fill in the brackets below, then paste everything under the line into Claude Code.

---

I want you to build a thumbnail render pipeline for my Roblox game and use it to make renders.

## My game
- Place name and placeId: [NAME, PLACEID]
- What the game is: [ONE OR TWO SENTENCES]
- Output folder: [FOLDER OUTSIDE THE GAME'S CODE]
- Number of thumbnails: [NUMBER]
- Shot types I want: [e.g. action with a creature or enemy, first person using a tool, players in a lobby, exploring a map area]
- Characters: [avatar user IDs, a group and which ranks, or NPC rigs]. Outfits and gear: [ASSET IDS OR NONE]
- Look: [e.g. bright, cartoony Roblox thumbnail with outlined characters]
- Reference images: [ATTACH A FEW]

## Safety rules
- Confirm the placeId before touching Studio.
- Ask me before changing the place. Work only inside one temporary folder, `workspace._ThumbStudio` (and a play-only `workspace._ThumbLive`).
- Do not edit, move or delete anything that already exists.
- Do not save or publish the place. Delete the temporary folder when finished, and restore the camera and any setting you changed.
- Tell me if Team Create autosave could have stored the temporary folder.

## How to work
1. **Learn the game first.** Find the character rigs, animations, tools, creatures or props, good camera locations and map areas. Ask me about anything you cannot find.
2. **Build a staging library** as a ModuleScript in the temporary folder, with functions to:
   - place the camera and position things relative to it (screen x, y and depth);
   - build a character from an avatar's HumanoidDescription, with outfit and gear;
   - pose characters and creatures by sampling real animation keyframes (KeyframeSequence and CurveAnimation), then adjust arms and head;
   - handle both Motor6D and AnimationConstraint rigs;
   - attach held tools the way the game does, using the tool's Grip;
   - add temporary lights;
   - turn on a mask: a magenta Highlight (AlwaysOnTop off, `DepthMode = Occluded`) on each subject model, not on their parent folder.
3. **Render in play mode** so the background is alive. Wait for streaming, hide PlayerGui, CoreGui and my own character, and lock the camera with `BindToRenderStep`.
4. **Capture each shot twice** from the same camera: a normal capture, then one with the mask on. If something moves across the subject between the two, capture again.
5. **Post-process with Python and Pillow** in one script:
   - crop and resize to 1920x1080;
   - find the subject from the pixels that turned magenta between the two captures;
   - brighten and saturate, soften the background slightly, and sharpen the subject;
   - add a white outline with a dark edge and a soft glow around subjects;
   - add effects as options (beams, sparkles, particles), plus a light vignette;
   - take brightness, outline strength and crop position as arguments.
6. **Keep a record** of every shot (id, base capture, mask capture, post settings) so any image can be re-rendered without Studio. Make a contact sheet script for review.
7. **Keep the library and shot scripts backed up on disk**, with a handoff notes file, so work survives a Studio restart or a long session.

## Pilot first
Make one pilot of each shot type and show me. Do not start the full batch until I approve. Apply my feedback to the library, not just to one image.

## Full batch
- You are the orchestrator. Use cheaper Haiku sub-agents to build the shots, one at a time, because there is only one Studio camera.
- Vary subjects, poses, outfits, skin tones, hair, camera angles and locations.
- Check the results on contact sheets after each batch. Redo bad ones, and tell me which are still weak.
- If I say I like a set, do not redo it.

## Quality checklist
- Full bodies in frame; nothing important cut off.
- No scenery, window frames or small objects blocking faces or the main subject.
- One clear main subject; characters spread out and posed differently.
- Held items sit correctly in the hand.
- Colors not washed out, and dark areas still readable.
- The same few avatars do not repeat across a set.

## When finished
Report the count per shot type, where the files are, which images are weak, and confirm what you cleaned up in Studio.
