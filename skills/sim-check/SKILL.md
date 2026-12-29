---
name: sim-check
description: Tests, judges and privately publishes a Roblox simulator, and drafts icon, thumbnails and description.
argument-hint: "[stage or problem]"
disable-model-invocation: true
---

# Check and release

## After every change
`py tools/check.py`. It finds wrong syntax, wrong Roblox API names and broken rules in seconds, without Studio.

## In Studio
Put the code in with `py tools/sync.py`, then drive it with `py tools/studio.py` (`schema 'null'` lists the tools: play, input, console, pictures). One session at a time uses Studio.
1. **New player:** empty save, real mouse and key input, no test commands. Note the second of the first action, first thing, first money, first upgrade. Compare with the design.
2. **Whole loop** in every zone, with test commands for money and luck. Buy, sell, rebirth, claim, rejoin: all there?
3. **Wrong use:** fire every remote with nothing, wrong types, NaN, infinity, -1, 1.5, a huge number, another player's things, and 100 times in a second. Nothing may change and
   nothing may break.
4. **Interruptions:** die, leave, open a window, or start again during the main action, a reveal and a purchase. Camera, controls and light must come back.
5. **Two players** (Test, Clients and Servers): see each other's things, steal, trade, visits, leaving.
6. **Devices:** small phone, tablet, PC in the device simulator, and quality level 1.
7. Read the console of client and server to the end. No errors, no repeated warnings.

Take a picture of everything you call good, and look at it. Studio slows down without focus, so its frame rate is no proof.

## Judging the whole game
Compare with the reference games by pictures. Score with the tables in sim-look, sim-ui and `sim-effects/references/review.md`, then answer honestly:
- Would I do the main action ten more times without a reward?
- What is new at minute 2, 10 and 60? What brings me back tomorrow?
- Which second would somebody record?
- What looks cheapest? Fix that first, then ask again. Two or three rounds are normal; stop when the weakest point is on the level of the references.

## Private publish, after the owner's yes
Check: clean `git status`, `check.py` ok, test commands closed outside Studio, an old save and an empty one load, products with id 0 cannot be bought, all assets belong to the owner of
the game and are approved. Then:
- **Save is not publish.** New servers load only the published version. The usual way: the owner presses File, Publish to Roblox in the place that was synced. Close older Studio windows first,
  they can put an old version back.
- Keep the experience private. Restart servers when the save version or the remotes changed.
- Write a build mark (commit and time) as an attribute of workspace and look at it in the live server.
- Then the owner plays on a real phone: speed, thumbs, sound, a real purchase of the cheapest item if there are products.

Before it is ever public (the owner decides): content questionnaire answered truthfully, paid random items declared, policy pages read again, current rules for reaching younger players
(fee or subscription, and a number of engaged older players first) looked up at https://create.roblox.com/docs/production/publishing/kids-and-select.

## Store page
- **Name:** short, the verb and the thing, searched on Roblox first.
- **Icon** (512 x 512): one face or thing, one emotion, no small text. Readable at 60 px.
- **Thumbnails** (1920 x 1080): one situation each, a small player, a huge thing, one big number or two words. Nothing important at the bottom edge. Make 3 to 5 with different ideas, not
  colours. Roblox tests them against each other. Build them from the game's own models (Blender render or a Studio picture, then painted over).
- Show only what is in the game.
- **Description:** what you do in one line, 4 to 6 points, codes, controls.

## After players come
Look at: leaving in the first minute and first three, day 1, playtime, where the onboarding funnel leaks. Repair the earliest leak first. One change per version, or you will not
know what helped. A small update every 2 to 4 weeks beats a big one in three months.

Sources: Roblox docs and roblox-brain (MIT). See NOTICE.md of the repository.
