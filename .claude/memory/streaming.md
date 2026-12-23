---
name: streaming
description: StreamingEnabled is on - what client code has to do so things still work after they unload and load again
metadata:
  type: project
---

`StreamingEnabled` is on, with a target radius of 1024 studs, a minimum of 64, and `Opportunistic` stream out. Anything in the Workspace can be missing on a client, and can leave and come back.

**Rules**
- A component whose model the client uses sets `self.Instance.ModelStreamingMode = Enum.ModelStreamingMode.Atomic` at the start of the server's `Construct`. Then the whole model comes and goes at once, and the client's `Construct` and `Removing` run each time. Doors, containers, beds, hat hangers, light switches and typewriters do this.
- `Removing` destroys everything the client's `Construct` made, and puts back anything it moved, like a door or lid. `Construct` may get the same parts again.
- `Construct` shows the current state without a sound or animation: a door that streams in open is just open.
- Never wait for another player's body parts with a timeout. They can stream in minutes later, and again after that. Look them up each time, like `FootstepController:FindParts`, or listen with `DescendantAdded`.

**How to test:** in a playtest, anchor the character on the server and move it thousands of studs away. After about 15 seconds the map is gone on the client. Move it back and count the prompts and sounds.

**Pitfall:** badge models lie on their back with their top to +Z. A viewport camera that looks down at them has to be turned around, or they show upside down.
