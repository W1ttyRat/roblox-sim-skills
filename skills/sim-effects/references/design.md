# Designing an effect

Adapted for Roblox from effekseer-vfx-skill (https://github.com/kanaworksai-hue/effekseer-vfx-skill), MIT License, Copyright (c) 2026 東京AI映像合同会社; full text in licenses/effekseer-vfx-skill.txt of the repository.
The numbers are starting points. The picture decides.

## Why an effect looks like a sticker
One picture that grows and fades. A real effect has all five:
1. **Phases:** wind-up, contact, body, aftermath, exit.
2. **Three values:** a small white-hot core, a saturated body, a darker edge or remains.
3. **A shape that changes:** it breaks, sweeps or tears open, not only scale and fade.
4. **Changing speed:** out fast, then hang and sink.
5. **An answer from the world:** light, shake, dust, marks on the ground.

## Phases
| Phase | Seconds | What |
|---|---|---|
| Wind-up | .03 to .25 | small glow that shrinks, inward lines, ground warning. Heavier blows wait longer |
| Contact | .03 to .08 | white star, 1.5 to 2 times the body, gone at once |
| Body | .13 to .35 | the main shape snaps in and breaks up, a ring runs out |
| Aftermath | .15 to .65 | sparks, debris, embers with weight |
| Exit | .3 to 1 | smoke, cooling cracks, last motes |

- Let layers take over from each other: the flash leaves first, the shape holds, debris still moves, smoke thins last.
- A frequent light hit stays under about .5 seconds and gets no smoke tail. Save length and size for heavy blows and bosses.
- Heal, shield and buff: no white flash. Fade in softly, rise, overshoot a little.
- Charge: a long pull inward, one release. If the release is huge and the pull is weak, build the pull first.
- Projectile: head, trail that stays in the world, bits that fall off. The impact is an effect of its own, spraying along the line of the shot.

## Elements
Two elements must differ in at least three of shape, motion, rhythm, material and aftermath. Another colour is not another element.

| Element | Shape | Motion | Rhythm | Aftermath |
|---|---|---|---|---|
| Stone, plain steel | jagged burst, speed lines | out, then drops | shortest | sparks, dust, stones |
| Fire | billows, tongues | rises, wobbles | medium, long tail | embers up, dark smoke |
| Ice | prisms, shards | overshoots, holds still, shatters | has a pause | shards fall, cold mist sinks |
| Storm | jagged lines | does not travel, strikes again | strike, echo, flicker | crawling arcs, cracks |
| Void | vortex, black core | pulls inward | long pull, one release | motes drawn in |
| Sun, holy | seal, pillar of light | straight up or down | eases in, holds | rising rings, twinkles |
| Leaf | blades of leaf, coils | swirls, drifts | soft start, long float | leaves that sway down |
| Poison | cloud, bubbles | slow, sinks | slowest | bubbles, hanging fumes |

(Leaf is ours, the others follow the source.)

## Building shapes
- Broken arcs instead of full rings: several strokes of 60 to 200 degrees with their own radius, tilt and width.
- Every layer names its job. If removing it changes nothing, leave it out.
- One long thin line across the blow at release makes it feel sharp.
- A slash lies in a tilted plane, not flat to the camera: wide dim afterimage a little late, saturated body, thin white edge, sparks along the arc.
- Glow turns into smoke: the light goes out first, a grey copy of the shape lingers.
- Ground contact: rolling dust, stones that land, a scorch or crack that cools.
- Sizes and birth times in two or three tiers. Equal sparks in an even ball look like fireworks.
- Dark parts need a value people can see. Nearly black disappears in dark worlds.

## When it looks wrong
| Seen | First check | First change |
|---|---|---|
| White blob | which layer whitens it, turn them off one by one | shorter contact, then less glow |
| Black blob | size and angle of the dark layer | smaller, under the body |
| Flat | is there a dark value? | add an edge or remains, not more light |
| Weak hit | is anything there before the contact? | wind-up, then contact size |
| Empty tail | does the body die too early? | body longer, smoke later |
| Floating ball | does the head show a direction? | swept-back lines, tails of different length |
| Drifting sparks | constant speed? | higher speed with more `Drag`, then gravity |
| Like another effect | would grey pictures differ? | change shape and rhythm |
