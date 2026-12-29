---
name: sim-look
description: Art direction, world building, lighting and models for a Roblox simulator, with ways to make better assets for free.
argument-hint: "[what to build or judge]"
disable-model-invocation: true
---

# World and look

A cheap look rarely comes from too little detail. It comes from no plan: mixed styles, default light, equal sizes, empty ground, everything equally bright.

## 1. Style sheet first, half a page in DESIGN.md
- 3 to 5 reference pictures, seen side by side. Write what makes them work: shapes, edge, colour, light, camera.
- **One shape language** for everything (chunky blocks with studs, soft rounded low poly, sharp and tall ...). One treatment of edges and of surface.
- **Five colours with codes:** ground, second ground, sky, one accent, one danger. The accent belongs to things a player can take or press, nowhere else.
- **Values:** background light and pale, play area middle, collectables the most saturated and brightest.
- Per zone: other silhouettes and another layout first, then colour and light. In a grey picture the zones must still differ.

## 2. Layout in grey
- An avatar is about 5 studs tall. Doors 4 x 7, paths 6 or wider, 12 where many run. Jump height is about 7.
- From the spawn a player sees, without turning: what to do now, the base, and the far place they want to reach.
- Large, medium, small: one landmark per zone (40 to 100 studs), 5 to 10 middle shapes that frame the path, small things in groups of 3 to 7 with gaps between.
- Depth in three layers: something near the camera, the play area, far shapes in haze. No visible edge of the world: hills, water, cliffs or fog.
- Ground is never one flat colour plate: a second tone, a border, steps, tufts along walls and paths.
- Walk every route on foot, carrying the largest thing. Time it against the design.

## 3. Build
Choose the way per asset with [assets.md](references/assets.md). In short: big and geometric by code, organic and heroes in Blender or by Studio's generators, surfaces and
sky from free libraries. Everything then goes through the same colours and the same size of detail, or it looks collected.

By code:
- Write kit functions (`tree(size, seed)`, `rock`, `fence`, `lamp`) with 2 to 4 variants, random turn, size 0.85 to 1.15 and tiny colour changes from a fixed seed.
- Break the box: tapered stacks, tilted pieces, overlapping roofs, thick borders, a darker base and a lighter top. Three tones per object.
- Collect things need a silhouette of their own at 40 studs. Bigger rarity means another shape, not only another colour.
- Sizes and offsets in steps of 0.25. Faces in one plane flicker: move one by 0.02 or more. Small decoration: no collision, no touch, no query.
- Use few materials. `SmoothPlastic` for a clean look, real materials only if the whole game has them.

## 4. Light
Defaults look like a test place. Set all of this per zone, and blend when a player walks over:
- `LightingStyle`, chosen once in Studio: Realistic for depth and shadows, Soft for flat and bright. A low sun (`ClockTime` about 9 or 15) gives long shadows.
- Warm light and cool shadow, or the other way round: `ColorShift_Top` against `OutdoorAmbient`. `EnvironmentDiffuseScale` and `EnvironmentSpecularScale` above 0, ambient lower.
- `Atmosphere` for depth (far things take the colour of the sky), your own sky, clouds.
- One `ColorCorrectionEffect` (saturation and contrast up to about 0.15), soft `Bloom` with a high threshold. Depth of field only for reveals.
- Point lights in few places and weak (about 0.25 to 1): they add up to white. Neon needs a darker colour or it turns white.
- Effects of the light quality vanish on weak phones: look at quality level 1 and 10.

## 5. Life
Nothing stands still: grass or flags sway, water moves, clouds, birds, dust in the light, a machine that turns, people at the stalls. All on the client, cheap, near the camera only.
Ambient sound belongs to it.

## 6. Judge
Take pictures from the spawn, from a player's camera in each zone, from above, and at phone size. Put them beside the references. Score 0 to 3:
| Name | Question |
|---|---|
| focus | Do I know at once where to look and go? |
| shape | Does it read in grey? Are sizes mixed? |
| depth | Near, middle and far? |
| colour | Few colours, accent only on what matters? |
| light | Is there a direction, shadow, warm against cool? |
| unity | Could all of it be from one maker? |
| life | Does something move in every view? |
| finish | No gaps, flicker, floating things, bare plates, visible edge? |

Fix the lowest one and look again, until all are 2 or more and focus and unity are 3. Tell the owner the scores, and which picture is the weakest.

Sources: Roblox docs and facts from roblox-brain (MIT). See NOTICE.md of the repository.
