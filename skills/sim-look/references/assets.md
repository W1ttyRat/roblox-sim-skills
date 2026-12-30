# Where assets come from
Checked 2026-12-30. Look at the licence again when you take something, and note source and licence of every foreign asset in `art/SOURCES.md`.
Ask the owner before installing a program. Uploads to Roblox are permanent and count as the owner's.

## Which way
| Need | First choice | Why |
|---|---|---|
| Buildings, fences, machines, blocky things | Luau kit functions | free, exact, easy to change, one style |
| Pets, creatures, props, tools, hero things | Blender by script, skill sim-model | real curves and bevels, still under control |
| A quick unusual prop | Studio's `generate_mesh`, `generate_procedural_model` | no installation; judge from all sides, throw away most |
| Common props | a CC0 pack in ONE style (Kenney, KayKit, Quaternius) | consistent and clean |
| Surfaces, sky | Studio's `generate_material`, ambientCG, Poly Haven | tileable |
| Icons | rendered from the game's own models in Blender | matches the game better than any icon set |
| Characters on cards, store pictures | an image generator the owner uses, then cut out | best for painted 2D |
| Sounds | Creator Store library by id, `py tools/sounds.py` | licensed for Roblox, no upload |

## Open source programs
| Program | Licence | For | Use from here |
|---|---|---|---|
| **Blender** | GPL | models, bevels, baking, animation, icon and thumbnail renders | `blender -b -P script.py`, no window needed. The most useful one by far |
| MCP for Blender (`ahujasid/mcp-for-blender`) | GPL-3.0 | steering an open Blender live | third party, runs code in Blender; scripts alone are usually enough |
| Blockbench | GPL-3.0 | blocky models and simple animation by hand | for the owner |
| Material Maker | MIT | own tileable materials from nodes | also has a command line export |
| Krita, GIMP, Inkscape | GPL | painting, retouching, vector logos | Inkscape and GIMP run from the command line |
| Pixelorama | MIT | pixel art, flipbooks | for the owner |
| rembg | MIT | cuts out the background of pictures | Python; check the licence of the model it downloads |
| Upscayl | AGPL-3.0 | enlarging pictures | has a window |
| Effekseer | MIT | designing effects | Roblox cannot load them: render to a flipbook |
| Audacity, LMMS | GPL | cutting sounds, making music | for the owner |
| jsfxr | Unlicense | small game sounds from numbers | clicks, pops, coins |

The licence of a program does not touch what you make with it.

### AI models that make 3D
| Model | Licence | Note |
|---|---|---|
| TRELLIS.2 (Microsoft) | MIT | best open choice, but needs a strong NVIDIA card; one of its export parts (nvdiffrast) has terms of its own |
| TripoSR, TripoSG | MIT | lighter and rougher |
| Hunyuan3D 2.1 (Tencent) | own | **not licensed for the EU, the UK and South Korea.** Owners there must not use it, hosted versions included |
| Cube 3D (Roblox) | research only | use the generators inside Studio instead |

Without an NVIDIA card use Studio's generators. All of these give dense, uneven meshes: reduce and recolour them in Blender.

## Libraries
CC0, free without naming anybody: Kenney, ambientCG, Poly Haven, most KayKit packs. Quaternius: CC0 or its own QAL, depending on the pack. game-icons.net: CC BY 3.0, name the
author in the game's description. Freesound: differs per sound, take CC0 only. Never take models ripped from games, also not when a store calls them free.

**Creator Store models:** insert into an empty test place first. List every descendant. Delete all scripts, remotes, sounds and hidden parts, whatever the
description says, unless a script was read line by line. Fix scale, colours and collision to the style sheet.

## Blender by script
Pets, creatures and props are made with the skill sim-model, `../../sim-model/SKILL.md`: one JSON file per thing, one palette for the whole game, checks, pictures, files for Studio.
For shapes it cannot make (terrain pieces, trees with many leaves) write a script of your own with the same rules: apply all transforms, origin at the bottom centre, closed meshes, colours by UVs
on the same palette picture, look at rendered pictures before the export. Meshes that repeat stay one asset id.

Icons: open the `.blend` of the model, transparent background, one camera and light for all, 512 px, shown with an outline in the UI.

## AI pictures
Write one style text and keep it word for word for the whole set. Vary subject, pose and two main colours. Make the hardest three first and show them to the owner. Keep prompt and seed.
Make originals: no known characters, no names of living artists. Respect the terms and limits of the service, and use the owner's account only by its normal page.
