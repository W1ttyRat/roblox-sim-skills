---
name: sim-model
description: Builds pets, creatures and props for a Roblox simulator with Blender from simple shapes - coloured, checked, jointed for animation and ready to import.
argument-hint: "[what to build]"
disable-model-invocation: true
---

# Pets and props with Blender

You list simple shapes as numbers, the tool builds them, colours them from the shared palette, checks size and triangles, draws pictures and writes the files for Studio.
Use it for pets, creatures and everything a player looks at closely. Walls, fences and big plain things stay Luau kit functions (sim-look).

**Pets are rigid parts on `Motor6D` joints, not skinned meshes.** Body, head, four legs, tail. Roblox draws equal meshes with equal texture together, while moving skinned meshes
without a Humanoid cost it extra work each frame, and simulators have many pets on weak phones. Round shapes hide the joints. Take a skinned mesh only for one big creature that must bend.

## Steps
Blender is found and set up as in sim-animate. Start from the game's folder.
1. **Reference:** one picture of the whole thing on a plain background, from the side if possible, best one the owner likes. Write one sentence: which animal or thing, which one feature is pushed too far.
2. **Write `art/models/<name>.json`.** Begin from [fox.json](examples/fox.json) (pet) or [chest.json](examples/chest.json) (prop). Colours stand in `art/models/palette.json`, one for the whole game.
3. **Run**, a few seconds:
   `& "<blender.exe>" -b --factory-startup --python-exit-code 1 -P "${CLAUDE_SKILL_DIR}/tools/model.py" -- art/models/<name>.json art/models/palette.json build/models`
4. **Look at `build/models/<name>.png`:** front corner, side, back corner, above; below them front, black shape, beside a player, and small as from far away. Fix every `LOOK AT` line or say why it is meant.
   Name the weakest thing, change it, run again. Expect three rounds. `FAILED` writes no file for Studio.
5. **Animate** a pet with sim-animate: `"model": "build/models/<name>.blend"`, from its examples `fox_idle.json` and `fox_walk.json`.
6. **Into Studio.** Uploads are permanent, ask the owner first.
   - Once per palette: `py tools/upload.py models/palette`. Its id goes into `assets.json`. Then run step 3 again.
   - File > Import, choose `<name>.fbx`: Scale Unit Stud, World Forward Front, World Up Top, Merge Meshes off. Leave the model in Workspace.
   - `py tools/studio.py lua@ build/models/<name>.luau` sets the texture, makes the joints and puts the model into `ServerStorage.Models`. It evens out a turned or scaled import.
   - Look at it beside an avatar. A thing of one part may face backwards, check its front.

## The spec
Studs, as in Roblox: X right, Y up, **-Z is the front**, ground at 0. All places are places in the whole model, not in the part.

| Field | Meaning |
|---|---|
| `name`, `size`, `triangles` | wanted size `[x, y, z]`, more than 10 % off fails; most triangles allowed for all parts together |
| `reference`, `view` | optional picture and from where it was taken, `[turn, height]` in degrees: 0 front, 90 right side. Adds an outline comparison: blue is missing, orange is too much |
| `parts` | parents first. `parent`, `joint` (the point it turns around), `shapes`, `melt` |
| `"mirror": "FrontRight"` | instead of shapes: the same part on the other side |
| `melt` | `{"color": "fur", "triangles": 400}`: shapes of this colour in the part grow together like clay |

| Shape | Needs | Good for |
|---|---|---|
| `ball` | `size` | bodies, heads, eyes, feet |
| `box` | `size`, `edge` | planks, plates, machines. The edge is rounded by itself |
| `turned` | `profile` `[[radius, height], ...]` from below, `sides` | barrels, pots, wheels, coins, gems, mushrooms, cones |
| `plate` | `outline` `[[x, y], ...]`, `thick`, `edge` | ears, arches, blades, wings, stars, gears |
| `tube` | `points` `[[x, y, z, radius], ...]`, `sides` | legs, tails, horns, handles |

Every shape has a `color` and may have `at`, `turn` (degrees, like `CFrame.Angles`) and `"both": true` for a copy on the other side. `at` moves a tube too.

## Colour
- One palette picture for all models of the game, up to 64 names. Each name is light above and dark below, so shapes get soft shadows without a texture of their own. Add new names at the end.
- Markings (belly, muzzle, socks, stripes) are flat shapes of another colour that stand out a little. Not deeper than needed: only their edge is seen.
- 3 to 5 colours per pet: a main one on about 70 %, a light one, a dark one, one accent. A pet without contrast between face and eyes looks dead.
- Golden, shiny or dark versions: the same names with other codes in `palette_gold.json`, run once, upload the picture, and set it as `TextureID`. No new mesh.

## Pets that people want
- **The black shape first.** It must be this animal without colour, also in the small picture. One feature is far too big: ears, tail, horns.
- Head about half of the height, short legs, big feet. Eyes low and wide apart, tall, with one white light point each. Muzzle small.
- Unequal masses: head bigger than body, back higher or lower than the chest. Three equal balls look like a balloon toy.
- Nothing smaller than 0.1 studs, it does not show. No fur from shapes, it becomes lumps and thorns: use one or two clear tufts.
- Horns and ears start inside the head. Legs start inside the body, joint at the hip, so no gap opens when they swing.
- Better rarity: another shape (wings, crown, longer horns), then another palette, then effects.
- Originals only, no known characters.

## Props from their real parts
- Look up how the thing is built, then list its parts before writing: a chest is boards, posts, bands, hinge, lock, handles, nails. Build those, not a box with a picture.
- Boards differ a little in depth so that a line shows between them. Metal overlaps wood and stands out by 0.05 or more. The base is heavier than the top.
- Whatever moves (lid, wheel, drill) is a part of its own with its joint in the hinge. Look inside: an open chest needs walls and content.
- One thing catches the eye (gold lock, gem), the rest stays calm.

## Budget
| Thing | Triangles |
|---|---|
| small things that lie around in dozens | 100 to 500 |
| pets, props | 1,000 to 3,000 |
| hero, boss, landmark | up to 8,000, at most 20,000 per mesh |

- First cut what nobody sees, then `melt`, then `sides`. Seven parts are enough for a pet.
- Pets in the game: no collision, touch or query, moved and animated on each client only, stopped when far away. For very many or far ones import the same file with Merge Meshes on and let it hop as one piece.

After a change to the tool: `py tools/test_model.py "<blender.exe>"`.
Finished when it was seen in Studio, in the game's light, at a player's distance and at phone size. Pictures from Blender are not proof.

Sources: own tools; ideas on building from volumes, design rules and checks partly from roblox-3d-model by [SyphoDev](https://www.youtube.com/@SyphoDev), own terms; facts from the Roblox docs. See NOTICE.md of the repository.
