# Building effects like the good packs
Facts and rules from roblox-vfx by SyphoDev (https://www.youtube.com/@SyphoDev), rewritten and cut down for simulators. Under their terms: free, not for sale, name the source. See `licenses` in the repository.
Their numbers come from 22 open effect packs and tests in Studio. They are starting points; the picture decides.

## Settings that packs really use
- **Colour comes from `Brightness`, not from piling up glow.** Body layers: `LightEmission` 0, `LightInfluence` 0, `Brightness` 8 to 16. Brightness 1 is dim, 10 is full colour, 25 and more turns pale.
  Glowing accents: `LightEmission` 1 with Brightness 3 to 8.
- **A dark twin under each bright stroke:** same texture, dark, `LightEmission` 0, up to 1.25 times the size, lower `ZOffset`. This is what makes cartoon effects readable on a bright map.
- **Few particles, many layers.** Most layers emit 1 to 3 particles. Layers start at different times. A frequent hit needs 4 to 6 layers; 25 and more are for the rarest reveal only.
- Half of the pictures are flipbooks, 4x4, played once in about 0.4 s, with hard edges.
- Over half do not face the camera: `VelocityParallel` for streaks, `VelocityPerpendicular` for rings on the ground. Animate `Squash`.
- `Size` is half of the width you see: 4 gives 8 studs.
- Sequences must start at 0, end at 1 and never go back, or Roblox throws an error.

## Rules for shapes
1. **Show the thing itself.** Coins are coin meshes, leaves are leaves, broken rock is chunks of the rock that was hit. Particles are the dust around it, never a stand-in.
2. **Born from a point:** small or thin at first, swells, ends in points. No beam with the same width at both ends.
3. **Things break, only glow fades.** A mass ends in flecks that move and shrink.
4. One saturated main colour, a quieter second one. White only in the core at the peak.
5. Peak in the first quarter. The flash lasts 1 to 4 frames and is off at once. Layers die at different times.
6. Nothing perfectly even: turns, sizes and gaps differ.
7. No three or four hooked arms round a centre in any swirl or sign. It reads as a swastika and can get the game moderated.
8. A look the owner has accepted stays. Show a change beside it first.

## Mesh effects: strong and cheap
A Neon mesh that grows from small to large does more than a hundred particles: dome, flat ring, cone, cylinder shell, ring of splinters, crown of spikes. Size about 1.9 times, a quarter turn, 0.45 to 0.7 s,
random turn at the start, then thin and gone. Meshes have no moving texture: animate size, turn and transparency. A slash is 2 to 5 curved beams or meshes stacked on each other, not one.

## Timelines for simulators
| Effect | Course |
|---|---|
| Pick up | full size in one frame, a fifth of it by 0.15 s, last sparkles gone by 0.5 s. A row of coins goes off one after another |
| Hit on rock, tree, ore | star 2 frames, stop 0.05 s, chunks and dust away from the tool, ring on the ground, chunks shrink at 0.6 s |
| Upgrade, buff | no flash; 0.3 s rising from the feet, a ring, then a calm loop or nothing |
| Hatching, opening | dark and still, shaking that gets faster, light through the cracks, 1 to 2 frames of flash, colour fills from below, item with overshoot, quiet glow |
| Charging | a point, ring half size in 0.17 s and full by 1.3 s, sparks pulled in, faster and faster to the release |

## Flipbooks from Blender
`& "<blender.exe>" -b --factory-startup --python-exit-code 1 -P "<this skill>/tools/flipbook.py" -- <kind> art/fx/<name>.png [seed] [1024 or 512]`

| Kind | For |
|---|---|
| `puff` | dust, smoke, clouds, poison |
| `ring` | shock wave on the ground, landing, level up |
| `shards` | rock, ice, glass, crystals |
| `slash` | tool swings, wind |
| `star` | contact flash, sparkle, rare item |

- Grey with clear ground, coloured by the emitter. `<name>_look.png` beside it is the same on dark, for you to look at. Do not upload that one.
- Settings: `FlipbookLayout` Grid4x4, `FlipbookMode` OneShot, `FlipbookStartRandom` off, lifetime 0.3 to 0.6 s, random `Rotation` for puff, ring and shards.
- Other seeds give other shapes; two seeds per effect are enough. 512 is right for frequent ones on phones. Reuse textures between effects.
- A new kind is one function in the tool: shapes for a time from 0 to 1, inside a circle of radius 1. Water drops, leaves, bubbles and coins are made that way.
- Real objects (chunks, crystals, rings, domes) come from Blender as meshes by the recipe in sim-look, `references/assets.md`.

## Traps
- An emitter under an `Attachment` ignores `Shape`: everything is born in one point. For a box or sphere put it straight under a part.
- Preload the textures and meshes of all effects at joining, or the first play shows nothing or grey.
- A tween of a CFrame takes the shorter way: 260 degrees become 100 the other way. Spin with an angle per frame.
- A camera tween that still runs overwrites a cut. Cancel it first.
- Big shapes with added white become a flat white disc. Smaller core, coloured shell. Neon in a pale colour turns white too.
- A dark aura with `LightEmission` above 0 turns pink or grey. Use 0.
- Smoke stays above mid grey, see-through and rare, or it hides the hit. A sprite centred on the floor loses its lower half: raise it.
- `Highlight` does not fill from inside, and shows a frame before the part does.
- Glass bends light only on good graphics levels, and particles behind it vanish.
- `SurfaceAppearance` belongs only on a `MeshPart`.
- Judge from the camera distance with which the game starts, not from close by.
