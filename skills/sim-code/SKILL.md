---
name: sim-code
description: Sets up a Roblox simulator project with tested saves, purchases and tools, and holds the rules for remotes, structure and speed.
argument-hint: "[setup, or what to check]"
disable-model-invocation: true
---

# Code

## Setup of a new game
1. Make `D:\Roblox\<Name>` (or where the owner wants it), `git init`, branch `main`. Copy the content of `${CLAUDE_SKILL_DIR}/template` into it.
2. The owner makes an empty private experience, opens its place in Studio, and gives the place id for `place.json`. In Studio: MCP server on, and Studio access to API
   services on. Until then everything but Studio work can go on.
3. Tools, once per computer, after the owner's yes: put `luau-compile` and `luau` (github.com/luau-lang/luau, release `luau-windows.zip`), `luau-lsp`
   (github.com/JohnnyMorganz/luau-lsp, `luau-lsp-win64.zip`) and that repository's `scripts/globalTypes.d.luau` into `~/.luau-tools`.
4. Run `py tools/check.py`. It must be all ok before you change anything.
5. Write the project's `CLAUDE.md` from the block at the end, then commit.

## What the template holds
Only what players never see. Look, windows, rules and numbers are written new for every game.

| File | Job |
|---|---|
| `shared/Data.luau` | the save, its version steps, offline income. **You edit this** |
| `shared/Products.luau` | what Robux buys. **You edit this** |
| `shared/Remotes.luau` | list of all messages with their arguments, limit per second. **You edit the list** |
| `server/Save.luau`, `Sessions.luau`, `Shop.luau` | lock, load, autosave, shutdown, receipts, passes, policy. Do not edit without extending `tests/save.luau` |
| `tools/check.py` | syntax, Roblox types and all tests in seconds, without Studio. Run it after every change |
| `tools/sync.py` | puts `src` into the open place and removes scripts whose file is gone |
| `tools/studio.py` | drives Studio: run Luau, play, click, take pictures. `schema 'null'` lists its tools |
| `client/Sfx.luau`, `shared/Sounds.luau`, `tools/sounds.py` | plays sounds by name; the list, made by the tool; finds free sounds and measures them in Studio (see sim-effects) |
| `tools/build.py`, `upload.py` | a place file from code alone; pictures to ids in `assets.json` |

## Structure
- `shared`: numbers and pure rules as plain functions on a save (`Economy.buy(save, id)`). They run in `check.py`, so write a test for each rule with money or chance.
- `server`: decides. `client`: shows and asks. The world is built by server code, moving decoration and all effects by the client.
- One module per thing, a short comment on top, `--!strict`, tabs. Under about 400 lines; data in tables, not in branches.
- State for the UI: the owner gets the save through `State`, others read attributes on parts and players.

## Rules that lose players or money when broken
**Remotes.** The client sends a wish, never a price, an amount or a result. Listen with `Remotes.on(name, perSecond, handler)`. Check every argument: type, range with
`Remotes.number`, whole number, allowed list. Check ownership, distance and state on the server, and again after anything that waits. Spend before you wait.

**Saves.** Only plain values. Never rename or reuse a live field. New field on top: add it to `Data.new`. New field inside a table, or a changed meaning: raise `VERSION`
and add a step. Save at once after something very rare. A failed load never leads to a write. Old servers refuse newer saves, so restart servers after such an update.

**Purchases.** One `ProcessReceipt`. The gift and the purchase id go into the same save, and only then "granted". Never give anything from
`PromptProductPurchaseFinished`. A failed ownership call means unknown, not "no".

**Test commands** only work under `RunService:IsStudio()`, checked on the server.

## Speed (phones are the target)
- Studio runs client and server in one and slows down without focus. Judge speed on a real phone; use Studio to compare before and after from the same view.
- First suspects: many different meshes and materials (equal ones are drawn together), see-through layers over each other, shadows, big textures, too many moving parts.
- Move many props with one loop and `workspace:BulkMoveTo`. No script per prop. Build under an unparented folder, attach once.
- Pool effects. Disconnect and clear everything per player on `PlayerRemoving`. Limit work per frame by time, not by count.
- A map wider than about 1,500 studs, or more than about 10,000 parts: plan `StreamingEnabled` from the start. Then far parts may be missing on the client: send ids, wait for parts.

## Block for the project's CLAUDE.md
Fill in the real path of the skills folder. This is what brings the skills back in later sessions, only when needed.
```markdown
# <Name>
Roblox simulator. `DESIGN.md` holds decisions, `PROGRESS.md` the state, `src/shared` all numbers. Go on with `/sim-game`.
After each code change: `py tools/check.py`. Look at pictures from Studio before saying that something looks right.
Before work of a kind, read its skill in <skills folder>: `sim-code` code, saves, remotes, purchases; `sim-economy` numbers, odds, shop;
`sim-look` world, light; `sim-model` pets and props with Blender; `sim-animate` animations with Blender; `sim-effects` effects, sound, reveals; `sim-ui` windows, HUD; `sim-check` testing, publishing. Only the one you need.
Only one session uses Studio at a time.
```

Sources: own tested code, and facts from roblox-brain and roblox-suite (both MIT). See NOTICE.md of the repository.
