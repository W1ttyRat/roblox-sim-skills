---
name: sim-economy
description: Prices, odds, luck, variants, rebirth, offline income and Robux items for a Roblox simulator, checked by a simulation that runs the game's own code.
disable-model-invocation: true
---

# Economy

Every number lives once, in `src/shared/Economy.luau` and the data modules beside it. Game, windows and simulation all read it there.

## Order of work
1. Take the pace targets from `DESIGN.md`. Start values when it has none: first upgrade within 30 s, something new every 2 to 3 min in the first
   20 min, second zone at 5 to 10 min, first rebirth at 25 to 45 min, last zone of the first version on day 2 to 4.
2. Write income and prices with the formulas below.
3. Copy [pace.luau](pace.luau) to `tests/pace.luau`, offer the two functions it names, set its targets and run `py tools/check.py pace`. Change numbers, not
   the test, until it passes. The simulated player is greedy and never pauses, so real players take longer.
4. Look at the list it prints: an upgrade bought never or always first is badly priced. A flat stretch without anything new needs content, not cheaper prices.
5. Play the first ten minutes by hand. Numbers that pass can still feel slow.

## Formulas
| What | Formula | Start with |
|---|---|---|
| Price of the next level | `base * growth ^ level` | growth 1.07 to 1.15 when bought very often, 1.2 to 1.5 for some dozens, 2 to 4 for rare big steps |
| Buy many | add real prices one by one until money or the highest level ends it | never a loop without an end or a price of 0 |
| Income of a thing | zone base x rarity x variant x level | zones 3 to 4 times apart, and let a rare one of an old zone beat a common one of the next |
| Rebirth price | `base * growth ^ count` | each rebirth takes 1.2 to 1.5 times as long as the last |
| Rebirth bonus | `q ^ count`, or `1 + q * count` | adding gets weak soon; multiplying needs prices that grow with it |
| Offline income | `min(away, cap) * rate * share` | share 0.25 to 0.5, cap 8 to 12 h, only in `Data.opened` |

- A rebirth must open something (zone, tool, slot, look), not only multiply. The way back must take minutes.
- Numbers are doubles: whole up to 2^53. Show `1.23M`; round first, then choose the suffix, or 999,950 becomes "1000.0K".
- Sinks grow with income. An event gets a currency of its own, so it cannot break the main one.

## Chance
- One table per place. The chance of a rarity is `min(cap, luck * base)` and the most common one takes the rest: the sum is always 1.
  Test it: the sum is 1, and more luck never makes anything above the most common rarer, for luck from 1 to the highest possible.
- Variants (mutation, size, finish) are a second roll of their own. Show the chance of both together.
- The server rolls and saves before anything is shown. The window with the odds and the roll read the same table.
- Near misses may be shown only when the roll really was near.
- Bad luck needs a floor: a guarantee after n tries, or sure progress (merging, sets). A guarantee that is shown must exist on the server.

## Robux
- Ids are 0 and rows say "SOON" until the owner has made the products. Prices come from Roblox at runtime, never from the code. The owner sets them; you suggest
  a range from the reference games.
- Good first set: income x2, luck x2, comfort (auto, sell anywhere, more room), VIP look, a short boost, one cheap starter pack. Everything stays reachable for free.
- A trial of a pass counts as owned while it runs, so apply passes live and never save what they give. Permanent gifts only with `GetPassOwnershipAsync(player, id).Owned`.
- No false discounts, no countdown that starts again, no "last chance", no prompt during an action or a reveal.
- Likes and favourites cannot be read by scripts. Only group membership can (`IsInGroupAsync` on the server).

### Paid random items
Read https://create.roblox.com/docs/production/monetization/paid-random-items before the first product. In short, as of 2026-11:
- It counts as soon as Robux can buy the roll, the money for the roll, or luck. Then **everybody** sees the real percentage of every outcome before
  paying, behind a button that says "Info" or "Details" if there are too many. Boosts say their effect in numbers and the odds change while they run.
- Players with the attribute `Restricted` (set by `Shop.luau`) get no offer that adds rolls, luck or money. Free play stays open. The server refuses too.
- Trading of paid random things only where `IsPaidItemTradingAllowed`. Declare all this in the content questionnaire.

Sources: Roblox docs, and facts from roblox-simulator-economy (awesome-gamedev-agent-skills, Apache-2.0) and roblox-brain (MIT). See NOTICE.md of the repository.
