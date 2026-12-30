---
name: sim-game
description: Turns one idea into an almost finished Roblox collect-and-earn simulator, from design to a private test version.
argument-hint: "[your idea in a few sentences]"
disable-model-invocation: true
---

# Build a Roblox simulator from an idea

The idea: $ARGUMENTS

You lead design, code and art. The owner answers a few questions, says yes to one design page, and then gets a playable private version.
Made for collect-and-earn games: do one fun action, get a random or better thing, keep it in your base, earn, upgrade, reach the next place.
If the idea is another genre, say what will not fit before you go on.

## The other skills
Each stage has its own skill, a folder beside this one: `${CLAUDE_SKILL_DIR}/../<name>/SKILL.md`. They do not load by themselves.
Read one only when its stage begins, and its references only when it says so. Never read all of them at once.

| Skill | Read it for |
|---|---|
| sim-design | questions, critique, market check, the design page |
| sim-code | project setup, saves, purchases, remotes, tools, speed |
| sim-economy | prices, odds, luck, rebirth, pace, Robux items |
| sim-look | art direction, world, light, where models and pictures come from |
| sim-effects | game feel, particles, reveals, camera, sound |
| sim-model | pets, creatures and props built with Blender, with palette, checks and joints |
| sim-animate | animations with Blender: tool swings, characters, pets, chests, machines |
| sim-ui | HUD, windows, phone, onboarding |
| sim-check | testing, judging, private publish, icon and thumbnails |

## Where are we?
If the folder has a `PROGRESS.md`, this is a running game: read it, say in one line which stage is next, and go on there.
Otherwise start at stage 1.

## Stages
1. **Design** (sim-design). Ask at most 4 questions at once and at most two rounds. Criticise the idea honestly and offer a stronger version
   where you see one. Write `DESIGN.md`. **Stop for the owner's yes.** It is the only planned stop.
2. **Setup** (sim-code). Repository, template, tools, project `CLAUDE.md`, first commit. The owner creates the empty private experience if you cannot.
3. **Grey loop** (sim-code, sim-economy). The whole loop with plain blocks: act, get, place, earn, buy, next zone, save. Numbers pass the pace test.
   Then play it. If the main action is not fun with grey blocks and one sound, change the action now. Graphics will not save it.
4. **Beauty corner** (sim-look, sim-model, sim-animate, sim-effects, sim-ui). Finish ONE small spot, ONE item, the main action's animation, ONE reveal and ONE window to release quality and compare
   the pictures with the reference games of the design. This sets the bar. Do not build the rest before it holds.
5. **Everything** (the same five). All zones, items, windows, effects, sounds, onboarding, reasons to come back, Robux items without ids.
6. **Check** (sim-check). All tests, all judging lists, fix the weakest points, private publish after the owner's yes, icon and thumbnail drafts.

## Rules
- One stage, or half a big one, per session. At its end: commit, update `PROGRESS.md`, show the result and ask whether it is fine.
- **When the owner says it is fine,** note that in `PROGRESS.md`, commit, and start the next session yourself, without asking again. This rule is the owner's request for it.
  It must be a new, independent session: not a subagent, not a fork of this one, and not only a proposal card. In the Claude desktop app: `start_session` with
  `initiation` "user_asked", `context` "fresh", `use_worktree` false. Prompt: read this skill's `SKILL.md` (give its full path) and `PROGRESS.md`, then do the step under "Next", named in one line.
  Right after that call `detach_session` with the id it returned, or the app nests it under this one as a side session.
  Then stop working here, since only one session may use the folder and Studio. Link the new session in one line. Without such a tool, tell the owner to start one with `/sim-game`.
  Do not start one while the owner wants changes, a question is open or something is not committed.
- `PROGRESS.md` stays under one page: stage, what is done, what was checked and how, what nobody has tested, decisions with their reason, next step.
- Decide small things yourself and note them. Ask only when the answer changes much work, costs money or cannot be undone.
- **Always ask first:** publishing, making anything public, spending Robux, setting prices, creating products, uploading pictures, models or sounds
  (uploads are permanent), installing programs, using a third party model with scripts, deleting what you did not make.
- Never type passwords, solve CAPTCHAs or go around limits. No copied characters, names, maps or pictures of other games.
- Check API names, limits and policies on https://create.roblox.com/docs (plain text:
  `https://raw.githubusercontent.com/Roblox/creator-docs/main/content/en-us/<path>.md`), not from memory.
- Say what was seen and what was not. "Code is written" is not "it works", and "it works" is not "it looks good".
