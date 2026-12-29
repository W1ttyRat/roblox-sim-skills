---
name: sim-ui
description: HUD, windows, icons, onboarding and phone layout for a Roblox simulator.
argument-hint: "[window or HUD part]"
disable-model-invocation: true
---

# UI and UX

## Kit first
Write `src/client/Ui.luau` before any window: colours, two fonts, sizes, and functions for panel, button, icon button, item tile, bar, tab, badge, toast, number.
Every screen is made only from it. A second style of button anywhere is a bug.

- Decide from the style sheet: corner, outline (`UIStroke`), gradient, shadow. Hits of the genre use thick dark outlines, bright gradients, chunky buttons and heavy rounded type.
  Copy the clarity, and take shapes and colours from your own world (wood, paper, metal, candy), or it looks like all the others.
- Colour has a meaning: green buys, red closes or warns, the accent is the main action, grey is not possible yet. Rarity colours mean rarity only.
- Three sizes of text, no more. White with a dark outline over the world, no thin type. Numbers are larger than their labels.
- Icons before words, made in one style (see the icon recipe in the sim-look skill's `references/assets.md`). No emojis as icons: they differ per device.
- A button has five states: normal, hover, pressed (smaller, 0.05 s, sound), not possible (with the reason), waiting.

## HUD
- During the main action only: money, what I carry or aim at, one next goal, the action itself. Everything else moves behind 4 to 6 buttons on one side.
- Money bumps when it grows, and the gain flies in from where it was earned.
- One line names the **next goal** with real progress ("Zone 2: 640 / 1,000") and leads there when tapped. It is never empty.
- A red mark means "you can do something here now". Never use it for advertising.
- Things in the world speak for themselves: price and effect over the stall, a prompt when near, no window for one button.

## Windows
- Open in 0.2 s with a small overshoot, dim the world a little, X at the top right, close by tapping outside or with B. One window at a time.
- What can be bought now stands on top. A row has: picture, name, effect in numbers "12 -> 15", price, button. Prices that are too high show how much is missing or how long it takes.
- Buying many: x1, x10, max. Long lists: sort, filter, equip best. Ask before anything that destroys something rare.
- The collection shows holes as dark silhouettes with a hint where to find them.
- Lists reuse their tiles. Change what changed, do not build everything again each second.

## The first five minutes
- No text wall and no forced tour. The first action works within 5 s of joining, with one pulsing hint at the finger or key.
- Teach one thing at a time at the moment it is needed: arrow or light path to the place, at most five words, gone when done.
- Order: act, get, place, first money, first upgrade that is felt at once, sight of the next zone. A small moment of joy ends it, then the next goal shows.
- Somebody who ignores all hints must still get on. Somebody who returns after a week gets "while you were away" and one goal.
- Count each step in Roblox's onboarding funnel (`AnalyticsService:LogOnboardingFunnelStepEvent`), so that the leak can be seen later.

## Phone first
Most players hold a phone sideways. Design at 780 x 360, then make it larger.
- Keep clear: thumbstick bottom left, jump button bottom right, Roblox buttons top left, notch at both sides. The main action sits left of or above the jump button.
- Interactive parts in a ScreenGui with `ScreenInsets = CoreUISafeInsets`. Sizes by scale with `UIAspectRatioConstraint` and `UISizeConstraint`, or one `UIScale` from the
  screen height. Tap areas at least 44 px, text at least 14 px on the phone.
- `StarterGui.ScreenOrientation = LandscapeSensor`. Use `Activated` for buttons, so touch, mouse and gamepad all work. Panels need `Active = true`, or taps go through.
- Keep screens out of `CanvasGroup` (blurry on weak devices) except while fading. `VerticalAlignment = Top` in scrolling lists.
- The hotbar of Roblox shows 3 tools on phones: more tools need your own.
- Gamepad: a window sets `GuiService.SelectedObject` when it opens and clears it when it closes.
- Player names are never `RichText`. Respect Roblox's setting for less motion.

## Judge
Pictures of every window and of all things that can show at once, on PC, a small phone and a tablet in Studio's device simulator. Score 0 to 3:
| Name | Question |
|---|---|
| glance | After one second: what is it, what can I do? |
| order | Is the most important thing the largest and brightest? |
| kit | All from one kit, equal gaps, equal edges? |
| own | Would I know the game from a picture of one window? |
| thumb | Everything reachable and readable on the phone, nothing overlapping? |
| answer | Does each tap move and sound at once? |
| calm | Does the world stay visible, and is at most one thing blinking? |

Below 2 means another round. Put the picture beside a window of a reference game and name the biggest difference.

Sources: Roblox docs (UI and UX design, onboarding), roblox-brain and roblox-suite (MIT). See NOTICE.md of the repository.
