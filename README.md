# Roblox simulator skills for Claude Code

Describe an idea, answer a few questions, say yes to a design page, and Claude builds a collect-and-earn Roblox simulator up to a private test version.

```
/sim-game You dig for fossils in a cliff, carry them home before the tide comes, and build skeletons that earn money
```

| Skill | Job |
|---|---|
| `/sim-game` | leads through the stages: design, setup, grey loop, beauty corner, everything, check |
| `/sim-design` | questions, honest critique, market check, design page |
| `/sim-code` | project setup, tested saves and purchases, tools, rules |
| `/sim-economy` | prices, odds, shop, and a simulation that runs the game's own code |
| `/sim-look` | art direction, world, light, free ways to make assets |
| `/sim-model` | pets, creatures and props built with Blender, jointed and ready to import |
| `/sim-animate` | animations made with Blender: tool swings, characters, pets, chests, machines |
| `/sim-effects` | game feel, effects, reveals, sound |
| `/sim-ui` | HUD, windows, onboarding, phone |
| `/sim-check` | testing, judging, private publish, store page |

**They cost nothing until used.** All are marked `disable-model-invocation`, so Claude does not see them in other projects. They start only when you type their name.
`/sim-game` reads the others one at a time, and each game's `CLAUDE.md` points to them for later sessions.

## Install (Windows)
```powershell
git clone https://github.com/W1ttyRat/roblox-sim-skills
.\roblox-sim-skills\install.ps1
```
On a Mac or Linux copy the folders in `skills` to `~/.claude/skills`. The Studio tools are made for Windows.

Needs Python 3, Git, Roblox Studio with its MCP server, and the free Luau tools named in `sim-code`.
Blender 5 for animations, effect textures and models.

## What to expect
The look, the windows and the rules are made new for every game. Only the parts that players never see (saves, purchases, tools) come from a tested template.
A finished game still needs you: playing it on a phone, listening to it, prices, and the decision to publish.

MIT licence, except the parts after SyphoDev named in the notice, which may not be sold. Sources in [NOTICE.md](NOTICE.md).
