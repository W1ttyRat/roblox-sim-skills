---
name: sim-animate
description: High quality animations for a Roblox simulator, made with Blender - tool swings, characters, pets, chests, machines - and checked by pictures before Studio.
argument-hint: "[what should move]"
disable-model-invocation: true
---

# Animation with Blender

You write the poses as numbers, Blender makes the curves between them, bends the legs, checks and draws them. Studio gets every frame, so it looks there as in Blender.
Use it for the main action, characters, pets, chests and machines. A coin that spins, a button or a thing that pops up stays a tween in code.

## Setup, once per computer
Blender 5 or newer. Look for it in this order: environment variable `BLENDER`, `blender` on the path, `C:\Program Files\Blender Foundation`, `D:\Blender`. If it is missing, ask the owner to install it
from blender.org. Write the path into the game's `CLAUDE.md`.

## Steps
1. **One sentence:** who does what, how heavy is it, what should the player feel. For a real movement (dig, cast, chop) look up how people really do it: grip, feet, which part starts.
2. **Write the spec** in `art/anim/<name>.json`. Begin from the nearest one in [examples](examples): `swing.json` (character with tool), `chest.json` (thing), `pet_idle.json` (loop),
   `fox_idle.json` and `fox_walk.json` (four-legged pet with the real model).
3. **Run**, about ten seconds:
   `& "<blender.exe>" -b --factory-startup --python-exit-code 1 -P "${CLAUDE_SKILL_DIR}/tools/animate.py" -- art/anim/<name>.json build/anim`
4. **Look at `build/anim/<name>.png`:** top row from behind as in the game, bottom row from the side. Right limbs are orange, left ones blue. Fix every `LOOK AT` line or say why it is meant.
   Then change the weakest pose and run again. Expect two or three rounds.
5. **Into Studio:** `py tools/studio.py lua@ build/anim/<name>.luau`. It builds a `KeyframeSequence` in `ServerStorage.Animations`. Watch it on the real rig from the game's own camera.
6. **Publish:** the owner right-clicks the sequence, Save to Roblox. It must belong to the owner of the game. Put the id into `assets.json`. Before that, only a temporary id from
   `KeyframeSequenceProvider:RegisterKeyframeSequence` works, in Studio alone.

## The spec
| Field | Meaning |
|---|---|
| `name`, `seconds`, `loop`, `priority` | priority `Idle`, `Movement` or `Action` |
| `rig` | `"r15"` (block body), or `"own"` with all parts listed |
| `model` | with `rig` `"own"` and instead of `parts`: the `.blend` of sim-model, for example `build/models/Fox.blend`. Joints and pictures come from it |
| `parts` | own parts or a tool: `parent`, `joint` (from the parent's joint), `center` of its box (from its own joint), `size`. Parents first, one part without parent |
| `plant` | `["Right", "Left"]`: these feet stay on the ground, the legs bend by themselves. A step is then a `move` of the foot |
| `markers` | `{"Hit": 0.3}`, for sound and effects |
| `keys` | rising `t`, how to arrive there (`ease`), and the parts that have a pose at that moment |

- A pose is `[x, y, z]` in degrees or `{"turn": [...], "move": [...]}`, always from the rest pose and relative to the parent. A part that is not named glides on to its next key.
- Hanging limbs: **+X swings forward, +Z to the right**. Upright parts (torso, head): **+X leans back, -X forward**. +Y turns to the left. Elbows bend with +X, knees with -X.
- Angles add up along a chain. If the torso turns 35 to the left, the head needs about -35 to keep its eyes on the target.
- `ease`: `smooth`, `linear`, `hold`, `in` (speeds up, into a hit), `out` (slows down), `snap`, `overshoot`, `windup`, `spring`, `bounce`.
- A loop closes by itself and runs through the seam without a stop. Give all its parts a pose at 0.
- Own rig in the game: `Motor6D` joints whose part names equal the spec, no turn in `C0` and `C1`, and an `AnimationController` with an `Animator` made on the server.

## What makes it good
- **Five poses:** ready, wind-up, hit, follow-through, back to ready. Each reads as a black shape alone. Push it further than real life; block bodies swallow small angles.
- **Game time, not real time:** a frequent action takes 0.3 to 0.7 s, the way into the hit only 2 to 4 frames. Slow before fast gives weight, a short rest after the hit gives force. Even speed is dull.
- **Start from the ground:** hips, then chest, shoulder, hand, tool. Give each its key 0.03 to 0.06 s after the one before. Ears, tails, straps come last and swing over.
- The other arm goes against the blow. The head looks at the target, not at the floor. The body sinks into a hit by 0.2 to 0.5 studs. Feet stand still or clearly step.
- A walk is highest when one leg stands straight. A run is lowest just after landing and highest in the air, and the whole body leans, not only the waist. Arms go against the legs.
- Four-legged pets: a real walk moves the legs one by one, but short legs look best with crossed pairs (front right with back left). The foot on the ground goes back evenly, the other is lifted
  about 0.15 studs on its way forward, the body is lowest when the legs are spread. When the body breathes, move the legs the other way or the feet sink.
- Match the walk to the speed: legs of 0.95 studs that swing 26 degrees each way in 0.6 s cover 2.8 studs per second. `AdjustSpeed(speed / 2.8)`, at most about 3; faster needs its own hop or run.
- Idle loops: breath, weight shift, one small surprise. Different lengths for pets that stand together, or they move like one machine.
- Bigger tool: longer wind-up, deeper sink, later stop. Not the same swing with another model.

## Playing it
- `Animator:LoadAnimation` once per character and animation, keep the track, `Play` it again and again. A new track for each swing piles up until nothing plays (limit 256).
- The player's own character: load and play on that client. Pets and machines: on the server, or each client for things only it sees. `Length` is 0 until loaded, so preload.
- The normal fade of 0.1 s eats a fast wind-up: `Play(0.03)`. Stop with 0.1 to 0.15.
- A higher priority wins on every part that has a pose. An idle with legs stops the walk: leave the legs out, the tool gives unposed parts no weight.
- Connect a marker once per track. Markers start sound and effects only; the server counts the hit by its own clock.
- A hit stop is `AdjustSpeed(0)`. Remember the speed only if it is not stopped already.

After a change to the tool: `py tools/test_animate.py "<blender.exe>"`.
Finished when it was seen on the real rig in Studio while standing, walking and jumping. Pictures from Blender are not proof.

Sources: own tool; rules on timing, poses and playback partly from roblox-animation by [SyphoDev](https://www.youtube.com/@SyphoDev), own terms. See NOTICE.md of the repository.
