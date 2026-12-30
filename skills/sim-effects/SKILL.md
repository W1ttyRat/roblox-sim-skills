---
name: sim-effects
description: Game feel, particles, reveals, camera and sound for a Roblox simulator. For making the main action satisfying and rare moments worth a clip.
argument-hint: "[action or effect]"
disable-model-invocation: true
---

# Feel, effects and sound

## The main action first
Its movement, and that of chests, pets and machines, is made with Blender: skill sim-animate, `../sim-animate/SKILL.md`. Tween only simple things.

It happens thousands of times, so it gets the most work. Write its timeline in milliseconds and give every step an answer from the game:

| Step | Within | Give at least two of |
|---|---|---|
| press | 50 ms, on the client, before the server answers | pose, sound, squash, glow |
| wind-up | while held | pull back, rising tone, camera a little closer |
| hit | one frame | flash or white tint 0.05 s, stop of 0.03 to 0.08 s, burst, small shake, short low sound |
| result | 0.1 to 0.3 s | thing pops up with overshoot, number flies to the counter, counter bumps |
| ready | at once | clear sign that the next one can start |

- Stronger tools change the picture: further, wider, bigger chunks, deeper sound. A new level that only changes a number is not finished.
- A perfect hit looks and sounds different from a good one. Repeats rise in pitch (1.0, 1.06, 1.12 ...) and fall back after a pause.
- Same action, small differences: pitch +-6%, 3 sound takes, random turn. Exact repeats feel like a machine.
- Ease out for things that appear (`Back` for a small overshoot), ease in for things that leave. 0.15 to 0.3 s in, 0.1 to 0.2 s out. Nothing moves linearly except machines.
- The server decides the result. If it refuses, the client takes the show back calmly.

## Effects
1. Write one sentence: what should the player see and feel?
2. Plan phases and layers with [design.md](references/design.md). Its fighting elements are examples.
   Before building, read [craft.md](references/craft.md): settings of good packs, timelines, traps, and flipbooks (dust, rings, shards, slashes, stars) made with Blender.
3. Build from pooled helpers on the client. Everything ends by itself and follows the settings for graphics, flashes and shaking.
4. Take pictures at start, peak and end, PC and phone size, in a bright and a dark place. Look at them.
5. Judge with [review.md](references/review.md), fix the weakest point, repeat. Not seen means not done.

Roblox facts:
- `LightEmission` 1 adds light, 0 covers. Black that only adds light is invisible. `Brightness` counts only with `LightInfluence` 0.
- `Drag` gives a fast, then slow burst. `VelocityParallel` makes streaks. For one burst: `Rate` 0 and `Emit(n)`.
- An emitter makes at most 400 particles a second, 100 on phones, life up to 20 s. Fewer and larger beats many and tiny.
- Destroying an emitter kills its particles: turn it off, wait the longest life, then pool it. After moving a pooled trail call `Clear()`.
- Flipbooks may stop on phones low on memory: the effect must read without. `Highlight`: 255 per client, disabled ones count.
- No dissolve shader: break shapes up with pieces that leave at different times. Textures grey, colour in code.
- `rbxasset://textures/vfxpreview` works only in Studio. Upload every texture.
- Particles do not show in a `ViewportFrame` or `ScreenGui` (a 2D emitter is in beta).
- At most three glowing layers over the whole screen at once. **No fast flashing of the full screen**, also not for the rarest thing.

## Reveals: the clip people share
A reveal is a small film: question, tension, answer, afterglow.
- Length by rarity: common under 1 s, middle 2 to 3 s, rare 4 to 6 s, rarest 8 to 12 s. Each rarity has its **own idea and rhythm**, not a bigger copy.
- Hide before you show: sound, outline, colour, then the thing, then name, then odds. Odds count last.
- Contrast beats size: dark before light, still before fast, silence before the hit. Try it with grey blocks and sound; if that is dull, particles will not help.
- The result is saved before anything plays. Skippable once seen, and a skip jumps to the result. The show never lies about the odds.
- One owner for camera, controls, light and sound. Every end (done, skipped, died, left, error, time limit) goes through the same clean-up.
- The rarest ones are seen by the whole server (light in the sky, banner), so that others want it too.
- Judge muted and in grey: can you tell the rarity? Is it still good the tenth time?

## Sound
- List per action and window: press, hit, result, error, buy, upgrade, reward, ambience per zone, music. A silent button feels broken.
- One family of sounds: decide wood, glass, toy or metal and stay there. Two layers for big hits: a bright start and a low body.
- UI and rewards play flat (in `SoundService`), the world plays in 3D. Volume up to 1; music clearly under effects and lower during a reveal.
- **Find them with the template's tool**, no upload and no key needed. Write `art/sounds.json`, one entry for each thing that needs a sound, with Studio open run `py tools/sounds.py find`:
  ```json
  { "hitRock": { "find": ["stone hit", "rock impact"], "seconds": [0.1, 1.2] },
    "revealRare": { "find": ["magic reveal"], "seconds": [2, 8], "takes": 1, "ducks": true, "not": ["remix"] },
    "zoneMeadow": { "find": ["birds ambience"], "seconds": [20, 300], "group": "Ambience", "loop": true, "volume": 0.2 } }
  ```
  It measures every candidate in Studio, because the lengths in the store are often wrong, keeps up to 3 takes and writes `Sounds.luau`. Groups: Effects, Interface, Ambience, Music.
  `ids` names sounds chosen by hand, `ducks` lowers the music meanwhile. Names with too little in common are thrown away; if one stays silent, try other words.
- Read the printed names and makers. "Free" is what the uploader says: leave out sounds from films, games and known songs. Roblox's own come first.
- `py tools/sounds.py hear` plays all chosen ones in Studio. Let the owner listen, then replace what does not fit.
- In the game: `Sfx.play("hitRock", part, pitch)` from `client/Sfx.luau`, `Sfx.setVolume(group, 0 to 1)` for the settings, `Sfx.preload()` at joining. No ids anywhere else.
- Cut silence at the start of a file, or it sounds late. Every upload belongs to one account and must be allowed for this game, or others hear nothing.
- Settings: music, effects, fewer flashes, less shaking. Saved.

Nobody can judge sound from code. Say that it was not heard, and ask the owner to listen on speakers and a phone.

Sources: own rules, effekseer-vfx-skill, roblox-brain and roblox-suite (all MIT), craft.md and the way to find sounds after roblox-vfx and roblox-sfx by SyphoDev (own terms). See NOTICE.md of the repository.
