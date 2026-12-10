# Pirate Dice (prototype)

A semi-idle pirate roguelite for mobile browsers. The player rolls two dice to sail a ship token around a 24-tile ring, lands on events (fights, storms, ports, a tavern dice game, mystery events), drafts 1 of 3 upgrades on level-up, and duels the Navy Admiral after 30 rolls. Combat is the Pirate Captain dueling enemies face to face on a ship deck or in a cove. Leftover gold converts to doubloons for permanent upgrades between runs.

Inspiration: Rogue Legends (mobile). The appeal is the loop: roll, land, auto-resolve, choose a build, beat the boss timer.

## Current state

- Single self-contained file: `index.html` (HTML, CSS, JS inline, no build step, no dependencies).
- Only external load: Google Fonts (Pirata One, Nunito). The game must still work if fonts fail.
- Meta progress saved in `localStorage` key `pdl-meta-v1` as `{d, hp, atk, purse}`. Older saves used `hull` and `can`; the loader migrates them. Always wrap storage in try/catch. If keys are renamed, migrate old saves so nobody loses doubloons.
- Phone-first: designed for a 390px wide portrait screen, max width 480px.

## Code map (inside the single script block)

- `TY`, `BOARD`, `CELLS`: tile types, colors, the 24-tile layout, ring positions on a 7x7 grid. Cursed cove tiles sit at positions 7 and 17.
- `tileInfo(t)`, `showTip(i)`: the tap or landing label for each tile, built from live numbers.
- `RARITY`, `TIERS`: draft odds per tier (Common, Uncommon, Rare, Legendary, Mythic), rising with level and port visits. Tune odds here.
- `SK`: upgrade definitions. `v` holds the value per tier, `d(v)` builds the card text from that value. Up to 3 picks per upgrade (`MAXPICK`), values add up. `drawCards()` rolls the 1-of-3 draft, `learn(id, tier)` applies it.
- `newRun()`, `G`: run state.
- Roll flow: `#roll` click, `move()`, `land()`, `endTurn()`.
- `fight(kind, done)`: the Captain's auto-duel in a modal, run as a timed sequence per round. `FOES` holds base enemy stats and `foeStats(kind)` scales them with `F() = 1 + rollsUsed * 0.04`. The boss does not scale.
- `shop()`, `tavern()`, `mystery()`, `over()`, `chest()`: the other screens.
- `modal(html, opts)`: generic overlay with option buttons.

## Balance (first pass, change freely but keep a free player able to win)

- Start: 120 HP, 12 attack, 2 armor, 5% crit. XP to next level: `14 + level * 10`. Level-up heals 30%.
- Foes (base, before scaling): merchant deck guard 36 HP / 4 atk, rival pirate 55 / 7, cursed skeleton (cove tile) 48 / 6, Navy marine 66 / 8, Navy Admiral boss 420 / 18 / 3 armor.

## Product rules (the owner set these, do not change without asking)

- No PvP. Single-player only.
- Monetization comes later. Paying for power is allowed in single-player, but tune every number for a free player first. A free player must be able to beat everything with good choices. No randomized paid packs (loot boxes).
- No logos, brand names, or extra screens until the game passes its playtest.
- Visual polish matters, but the loop comes first.

## Writing rules

- No em dashes anywhere in player-facing text or docs. Use commas, colons, or periods.
- Upgrade and event text uses exact numbers and clear triggers, with keywords in bold.

## How to work

- Make one change at a time and keep the game playable after each one.
- After every change, run the autoplay smoke test: `python tools/autoplay.py index.html 5`. It plays full runs headlessly and reports page errors and how runs ended. Update its selectors if the markup changes. Playwright and Chromium are already installed on this machine.
- Zero page errors is the bar. If the bot wins every run, the game is too easy. If it never reaches roll 30, it is too hard.
- This machine is Windows with PowerShell 5. Use `python`, not `python3`, and run commands one per line, since PowerShell 5 has no `&&`.
- Always use `git --no-pager` for log, diff, and show. Never run commands that open an interactive viewer or editor.
- Keep it one file unless it grows past roughly 1,500 lines. Then split into `index.html`, `styles.css`, and `game.js` with no build step.

## Success test

Send the link to 5 friends. Success means 3 of them start a second run without being asked.
