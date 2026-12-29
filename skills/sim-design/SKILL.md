---
name: sim-design
description: Turns an idea for a Roblox simulator into a tested design page, with questions, critique and a market check.
argument-hint: "[idea]"
disable-model-invocation: true
---

# Design a simulator

Result: `DESIGN.md` from [design-template.md](references/design-template.md), at most 3 pages, that somebody could build from without asking.

## 1. Understand
Say the idea back in one sentence: **"You [verb] to get [things] that [earn/show], so you can [verb] further."** If that sentence is dull or needs
"and then", work on it first. Look for the answer yourself; ask only what the owner alone knows. Good questions, at most 4 at once, each with a recommended answer:
- What should a player tell a friend after five minutes? (the moment)
- Alone, side by side, or against each other? (steal, trade, visit, help)
- Which look: bright blocks, smooth low poly, painted, dark and lit? Name two games or pictures as reference.
- What must it have, what must it never have?

## 2. Look at the market, 15 minutes
Read [market.md](references/market.md) for how the current hits are built. Then refresh it for this idea: public charts and game data need no login
(addresses in that file). Pick 3 to 5 reference games. For each: numbers, the loop in one line, what its thumbnails sell, what it charges for,
what its players complain about. Look at the pictures, not only the text. Search the planned name: an exact or near match of a big game is out.

## 3. Criticise
Score 0 to 3 and show the table to the owner. Anything under 2 needs a change to the idea, not a promise.

| Name | Question |
|---|---|
| verb | Is the main action fun in the hand 200 times, and does it take skill or timing? |
| picture | Does one still picture explain the game: who am I, what is huge or rare, what is the danger? |
| growth | Can a player SEE getting stronger (further, bigger, faster), not only read a number? |
| chance | Is there a moment of "what is it?" every 10 to 30 seconds? |
| others | Does another player change my minute? |
| depth | Is there something new to do, not only a bigger number, at 10 min, 1 h, day 2 and day 7? |
| own | What do we have that none of the reference games has? One thing, in one sentence |
| build | Can code, blocks and free tools make it look good? Many characters or animals are the usual trap |

Name the biggest risk and the cheapest way to test it in the grey loop. If a simpler or stronger idea is close by, recommend it.

## 4. Decide depth
A thin loop is the usual weakness of a first game. Pick at least **two** of these, tied to the main action, and one from each of the last two rows:
- **Skill:** a perfect window, aim, a route, a risk (go further with the loot or bank it).
- **Choice:** builds that exclude each other, tools with different strengths, which things to keep in few slots.
- **Change:** weather, time of day, events that alter what is worth doing now.
- **Combining:** merge, breed, craft, mutations that stack.
- **People:** steal and defend, a shared goal of the server, trade (watch the policy), visits, rare catches seen by all.
- **Return:** things that grow while away, daily and weekly goals, a collection with holes, events.

Every system must feed the main action. If removing it changes nothing in the player's minute, leave it out.

## 5. Write it, then stop
Fill the template. Leave numbers as targets; the sim-economy skill turns them into prices. Give the owner a summary under 20 lines: the sentence,
the score table, the own idea, the biggest risk, what is left out. Ask for a yes.
