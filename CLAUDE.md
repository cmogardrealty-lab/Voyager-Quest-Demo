# Pirate Dice (prototype)

A semi-idle pirate roguelite for mobile browsers. The player rolls a d20 to sail a ship token around a 40-tile ring, lands on events (fights, storms, ports, a tavern dice game, mystery events), drafts 1 of 3 upgrades on level-up, and duels the Navy Admiral after 30 rolls. Combat is the Pirate Captain dueling enemies face to face on a ship deck or in a cove. Leftover gold converts to doubloons, which the player invests in the Doubloon Talent Track for permanent Captain progression between runs.

Inspiration: Rogue Legends (mobile). The appeal is the loop: roll, land, auto-resolve, choose a build, beat the boss timer.

## Current state

- Single self-contained file: `index.html` (HTML, CSS, JS inline, no build step, no dependencies).
- Only external load: Google Fonts (Pirata One, Nunito). The game must still work if fonts fail.
- Meta progress saved in `localStorage` key `pdl-meta-v1` as `{v: 4, d, hp, atk, arm, u2, u3, u4, sel, clr, best}` (doubloons, Talent Track ranks, Levels 2 to 4 unlocked, selected level, wins per level, furthest roll per level (furthest tile on Level 2)). Missing fields default to 0 (`sel` to 1), and an unlocked level marks the level before it as cleared, so v2 and v3 saves keep their record. Older saves used `{d, hull, can, purse}` and then `{d, hp, atk, purse}`; the loader migrates both so nobody loses doubloons or stat investments. Old purse ranks are refunded as doubloons at what they cost (30, 60, 90, and so on), because starting gold is now a free perk. Always wrap storage in try/catch. If keys are renamed, migrate old saves.
- Phone-first: designed for a 390px wide portrait screen, max width 480px. The play screen fills the viewport exactly (`.wrap` is a `100dvh` flex column) and must never scroll on 360x740 or 390x844.

## Levels

- `LEVELS` names them and holds each level's boss key, badge name, win bounty (60 / 80 / 100 / 120 doubloons, on top of banked gold), unlock rule, boss arrival text, optional voyage intro (`levelIntro()`) and end screen text. `G.lv` is the run's level, `L2()`, `L3()` and `L4()` test for Levels 2 to 4, `lvOpen(k)` tells if a level is unlocked. Level 1 is the 40-tile ring below. Beating the Admiral the first time sets `META.u2` and `META.sel = 2`, and the end screen says Level 2 is unlocked. Beating the Harbor Guard Captain the first time sets `META.u3` and `META.sel = 3` the same way, and beating Warden Halberd does the same for Level 4. On load, a win on any level in the saved run logs (newest 30, `pdl-run-logs-v1`) also unlocks the next level, for testers who won before it existed. The start screen and the chest open the Level Select screen (`levelSelect(back)`), a grid of numbered level tiles (`LV_MAX` playable, then `LV_SOON` locked Uncharted placeholders) with a status line per tile (New, Best roll N, Cleared, Locked). Tapping an unlocked tile selects it for the next voyage; a locked one previews its unlock rule. Talents, doubloons and rank carry across levels; every voyage starts fresh run state.
- Level 2, Coastal Watch Docks: a one-way 300-tile run. `genL2()` builds a new board each run from `L2_ZONES`: 4 zones of 75 tiles, exact counts per type, shuffled weighted by the counts left, never 3 of one type in a row, with fixed tiles (Ports at 55, 125, 180, 265, Watch Captain muster at 150, Harbor Guard Captain at 300). Tile 0 is the starting dock and is never landed on.
- Layout: a serpentine, `L2_W` (5) tiles per row joined by one connector tile at each turn (`l2Cell(i)`). A whole row fits a 360px screen, so the camera holds the row centered and only follows the ship down the chart, at 40% of the window height. `buildBoard(lv)` redraws the board each run for either level.
- Movement: no roll limit, no laps. Every Port passed mid-roll stops you for a shop visit. Tile 150 (until the Watch Captain is beaten) and tile 300 are hard stops (`hardStop()`): the ship halts there, the rest of the roll is lost, and the fight starts. The top-left badge shows tiles to the next landmark (`bossPill()`, updated every step).
- Foes scale with tile progress, not rolls: `prog()` is `G.pos / 10` on Level 2 (tile 300 equals roll 30 in `F()`). Watch Captain (`muster2`, 440 / 18 / 3, was 560 / 21) and Harbor Guard Captain (`boss2`, 970 / 29 / 4) are fixed (`fixed: 1`), and Execute does not work on them. Admiral's bane covers every level boss. The treasure map mystery costs 15% max HP on Level 2 instead of 2 rolls.
- Level 2 escalation comes from the zone mix (more Navy and coves later), so `escalate()` runs on Level 1 only.
- Level 3, The Ironclad Bastion: the Level 1 ring (`CELLS`, Ports at 0 and 20 on opposite corners), redrawn each run by `genL3()` from `L3_ZONES` with the same weighted shuffle and no-3-in-a-row rule as Level 2 (both use `genBoard(zones)`). Versus Level 1: Navy patrol 4 to 9, Merchant ship 7 to 5, Calm seas 3 to 1, Trade wind 3 to 2. No escalation. Each voyage opens with an intro (`levelIntro()`) about the doubled Navy garrison. 30-roll countdown to Warden Halberd (`boss3`, 1150 / 32 / 6). Silent ambush: just after roll `L3_WARN` (5) one `toast()` reads "A threat is approaching / 10 rolls", then no warnings or badge until roll `L3_AMBUSH` (15), when the Dockside Executioner (`muster3`, 520 / 20 / 4) attacks from `endTurn()`. Both are fixed, so Execute does not work on them; Admiral's bane covers every level boss, never the musters.
- Level 4, The Hunter's Blockade: the ring again (Ports at 0 and 20), reshuffled each run by `genL4()` from `L4_ZONES` with Level 1's tile counts. The intro says Captain Chaloner Ogle has thrown up a Royal Navy blockade. 30-roll countdown to Captain Chaloner Ogle (`boss4`, 1350 / 36 / 5). After roll `L4_MUSTER` (15) the Hunter's Lieutenant (`muster4`, 620 / 22 / 4) attacks. After each roll in `L4_TIGHTEN` (15, 20, 25) `blockade()` turns `L4_PER` (2) tiles into Navy patrols, never a Port, a Navy patrol or the ship's tile, Calm seas first, then Merchant ships, then anything, with a toast. Both foes are fixed; Execute is off on both and Admiral's bane covers Ogle only.

## Play screen layout (top to bottom)

- Top bar: Help (`#howb`, How to play) on the left, Active Power-ups strip (`#pups`, chips in `#sks`) on the right. Tapping the strip opens the Power-ups drawer (`powerUps()`), which shows each held upgrade at its current value (`puText()`). Past `PU_MAX` chips the rest fold into `+N`.
- Map window `#bw`: takes every spare pixel (`flex:1`). Only the window grows: tile size (`--ts`), the camera and ship movement are unchanged. Overlays inside it: boss countdown badge `#boss` (top-left; tiles to the next landmark on Level 2), toasts (`toast()`, `.toast`: the Level 3 threat warning and the Level 4 blockade), Map key `#keyb` and battle speed `#spd` (top-right), event line `#log` (bottom, hidden when empty), and the die `#die`.
- Bottom HUD `#hud`: XP bar with level, HP bar, then 4 equal stat boxes (Attack, Armor, Crit, Gold).
- Roll button `#roll`: full width, anchored at the bottom.
- When adding UI, keep it inside this column or in an overlay. Re-run the viewport check (360x740 and 390x844, `scrollHeight == innerHeight`) after any layout change.

## Code map (inside the single script block)

- `TY`, `BOARD`, `CELLS`, `N`, `SIDE`: tile types, colors, the 40-tile layout (ports at 0 and 20), ring positions on an 11x11 grid.
- `ESCALATE`, `TILES`, `escalate()`: `TILES` is this run's board, reset from `BOARD` in `newRun()`. At roll 10 the 3 Calm seas tiles become Rival pirates, at roll 20 the 3 Trade wind tiles become Navy patrols.
- `place()`, `CAM`: moves the ship token and pans the camera layer (`#cam`) so the ship stays centered in the `#bw` viewport.
- `tileInfo(t)`, `showTip(i)`: the tap or landing label for each tile, built from live numbers.
- `RARITY`, `TIERS`: draft odds per tier (Common, Uncommon, Rare, Legendary, Mythic), rising with level, port visits and rolls used. Tune odds here.
- `SK`: upgrade definitions. `v` holds the value per tier, `d(v)` builds the card text from that value. Up to 3 picks per upgrade (`MAXPICK`) unless `max` says otherwise, values add up. A `ramp` upgrade (Parry, Iron Breastplate, Keen Eye) does not stack: each pick replaces the last with a higher tier, and held tiers leave the draft. Execute and Last Stand are Mythic only, 1 pick each. Sea Legs is Uncommon, 1 pick: half storm damage, +1 Trade wind tile, +25% Calm seas gold. Tough as Nails asks for max HP or a heal (`toughChoice()`). Rum Flask heals after each won battle, capped by `RUM_CAP`. `drawCards()` rolls the 1-of-3 draft, `learn(id, tier)` applies it.
- `newRun()`, `G`: run state.
- Roll flow: `#roll` click rolls the d20 (`d20()`, `showD20()`), tumbles the die over the map (`dieRoll()`), settles it (`dieSettle()`, which then docks it as a small badge at the top of the map showing the roll), then `move()`, `land()`, `endTurn()`. The die's colours all come from `--die-*` CSS custom properties set per `.die[data-skin]`. `DIE_SKINS` lists the skins and `setDieSkin(id)` applies one: a future collectible skin is one CSS rule plus one entry. `move()` handles the once-per-lap mid-roll Port stop.
- `fight(kind, done)`: the Captain's auto-duel in a modal, run as a timed sequence per round. Strikes and Twin Flintlocks roll 2d6 for their swing (2 is 85%, 7 is 100%, 12 is 115%), each Bleed stack rolls 1d4, and each damage callout is a 3-line stack: value, dice pool (2d6, 9d4) and type (CUTLASS, CRIT, PISTOLS, BLEED, HIT, RUM), in 3 lanes `LANE_H` apart. The battle log shows each round as `R3 · Strike 2d6=9 · Bleed 9d4=25`. `FOES` holds base enemy stats and flat XP per tier. `foeStats(kind)` scales HP, Attack, Armor and gold with `F() = 1 + 0.03 * rollsUsed + 0.0009 * rollsUsed^2 + 0.01 * rollsPast20` (x1.39 at roll 10, x1.96 at 20, x2.81 at 30). The late term is a gentle extra ramp so Lv 8 to 10 builds feel pressure going into the Admiral. A term after roll 10 was tried and dropped: it cut fresh runs reaching roll 30 to about 2 in 10. XP does not scale. The boss does not scale.
- `TRACK`: the Doubloon Talent Track. `stats` holds each stat's per-rank value, cost (`base + step x ranks bought`) and max rank. `perks` unlock at Captain's Rank thresholds (total ranks). `capRank()`, `perk(id)`, `rankCost(t)` read it. Tune progression here.
- `shop()`, `tavern()`, `mystery()`, `over()`: the other screens. At a port each item can be bought once per visit, except the Ship surgeon, which can be hired again and again (its price still rises each time) so spare gold can always buy healing. `chest(earned)` opens the chest on the run's doubloons and shows the Talent Track.
- `modal(html, opts)`: generic overlay with option buttons. An option with `keep` runs without closing the overlay.
- Help for playtesters, added at the owner's request: `howTo(back)` is the How to play pop-up (top bar Help button `#howb` and the start screen), `mapKey()` is the Map key pop-up (`#keyb`, pinned in the map corner) built from `LEGEND`. `startScreen()` draws the start screen with its Playable Gameplay Demo tag. `levelSelect(back)` is the Level Select grid. Help screens and the Power-ups drawer are not logged as turn events (`turnScreen()` skips their titles). Keep their text in step with the rules when mechanics change.
- Telemetry: `window.__RUN_LOG__` records every run automatically: metadata, level, tester (`human`, or `ai` when `window.__TESTER_MODE__` is set), build tag (`BUILD`, or `window.__BUILD__`) and one `turns[]` entry per roll plus the Admiral, with auto notes. Hooks: `logStart()` in `newRun()`, `turnStart()` on each roll, `turnEnd()` in `endTurn()`, and `logFinish()` in `over()`. The modal titles of a turn become its event name. `assessRun()` writes the strengths and shortcomings. Finished runs go to `localStorage` key `pdl-run-logs-v1` (newest 30). `getRunLogs()`, `exportRunLogsCSV()` and `runLogRows(log)` give the data. The end screen's Save run log link downloads the run as CSV. The CSV has `Level` and `Level Name` columns (plus `Final Tile`, `Reached Boss`, and `Tile # After` per turn) so Level 1 and Level 2 runs stay apart. With `window.__TESTER_MODE__` set, `window.__PD__` exposes run state for scripted checks.
- Auto telemetry: `telSend()` (called from `logFinish()`) posts each finished human run to the Pirate Dice Run Logs Google Sheet through an Apps Script web app (`tools/telemetry-apps-script.gs`, which writes the Runs and Turns tabs and replaces rows for a repeated run ID). Set `TELEMETRY_WEBHOOK_URL` to the `/exec` URL; until it is an https URL, runs only wait in the queue. Payloads (`telPayload()`: run and turn rows from `runLogRows()` plus headers, no tester name) sit in `localStorage` key `pd_telemetry_queue_v1` (newest 100, one per run ID) and `telFlush()` sends them with a no-cors POST on load, on `online` and after each run. Hiding the tab mid-run queues an ABANDONED copy (removed if the player returns), and a real close tries `sendBeacon`. Autoplay runs (tester `ai`) are never sent. No tester name is collected: the old `pd_tester_v1` key is removed on load, so the sheet's Tester Tag column reads `anonymous`. `window.__TELEMETRY_URL__` overrides the URL for tests. CSV export is unchanged.

## Progression design (roguelite, not a fresh-run roguelike)

- The Navy Admiral has a steady, fixed power level: 900 HP, 28 Attack, 3 Armor. It never scales with rolls, ranks or level, so the player grows into it.
- Rank 0 (a fresh save): the voyage itself is a real challenge. Roughly 4 to 9 in 10 fresh runs reach roll 30 (10-run batches swing a lot), and the rest end in mid-run fights against skeletons and marines. The Admiral is tough. An exceptional player with sharp choices and build synergy can win, but a routine unranked run is not expected to. Even a lost run earns doubloons.
- As the player invests doubloons and climbs Captain's Ranks, the Admiral becomes reliably beatable, given sensible choices in the run. Nothing on the track is paid-only, so a free player gets there by playing.
- Benchmark ladder for the autoplay bot (10 runs each, `--meta`): Rank 0 reaches roll 30 in roughly 4 to 9 of 10 and wins rarely (about 0 to 2 in 10), Rank 6 (2/2/2) wins about half, Rank 12 (4/4/4) wins most (about 7 in 10, losses close), and higher ranks win nearly every run. If a tuning change breaks this curve, retune before shipping.

## Board and movement

- 40-tile perimeter ring on an 11x11 grid. The board is larger than the screen: a clipped sea-chart viewport follows the ship and keeps it centered, instead of shrinking all 40 tiles to fit. Tiles stay large enough to read and tap on 360px and 390px portrait screens.
- The board has sea-chart grid lines and a compass rose landmark in the middle. The Admiral countdown and the event line sit as overlays inside the map frame, so they are always visible without taking extra height.
- Movement is a single d20 roll: 1 to 20 tiles, 10.5 on average. 30 rolls per run.
- Tile labels (tap or land) stay inside the visible viewport.
- Once per lap (a lap starts on tile 0), sailing past a Port mid-roll stops there for a shop visit, then the rest of the roll continues tile by tile.
- With reduced motion on, the camera snaps to the ship instead of panning.

## Doubloon Talent Track

- Replaces the old 3-button chest shop. The Captain's chest still opens on each run's doubloons, then shows the track.
- Spending doubloons buys ranks in three core stats: Max HP, Attack and Armor. Each stat's next rank costs more than the last.
- Total ranks bought is the Captain's Rank. Reaching rank thresholds unlocks milestone perks (for example starting gold, a stronger level-up heal, a free draft reroll).
- Exact values and costs live in one constant in the script so they are easy to tune.
- The chest has a Reset talents & doubloons link (shown only when there is progress to lose) that asks for confirmation, then zeroes `META` for a fresh Rank 0 campaign. Rank and perks follow from the ranks, so nothing else needs clearing. Run logs are kept.

## Balance (first pass, change freely but keep a free player able to win)

- Armor blocks damage from each enemy hit, but every hit still deals at least `ARMOR_FLOOR` (40%) of its raw damage, so high Armor cannot shrink regular hits to 1 or 2.
- Start: 120 HP, 12 attack, 2 armor, 5% crit. XP to next level: `14 + level * 10`. Level-up heals 10% (25% with the Field surgeon perk).
- Foes (base, before scaling), with flat XP: Basic merchant deck guard 36 HP / 4 atk, 16 XP. Fighter rival pirate 55 / 7 and Navy marine 66 / 8, 28 XP. Elite cursed skeleton (cove tile) 72 / 9 / 2 armor, 40 XP, but only 48 / 6 / 1 armor through roll 5 so an early cove cannot end a fresh run. Boss Navy Admiral 900 / 28 / 3 armor, 100 XP. History: 700 / 24, then 780 / 26, then +15% HP and +2 Attack so wins feel earned at every rank.

## Product rules (the owner set these, do not change without asking)

- No PvP. Single-player only.
- Monetization comes later. Paying for power is allowed in single-player, but tune every number for a free player first. A free player must be able to beat everything with good choices. No randomized paid packs (loot boxes).
- No logos, brand names, or extra screens until the game passes its playtest.
- Visual polish matters, but the loop comes first.

## Writing rules

- No em dashes anywhere in player-facing text or docs. Use commas, colons, or periods.
- Upgrade and event text uses exact numbers and clear triggers, with keywords in bold.
- Upgrade cards are short: one line saying what this card's tier does. No caps, no rules explanations. Ramp cards show only the step, for example `12% -> 16%` or `+3 -> +5`. Drafts are called "a combat upgrade", not "1 of 3 upgrades".

## How to work

- Make one change at a time and keep the game playable after each one.
- After every change, run the autoplay smoke test: `python tools/autoplay.py index.html 5`. It plays full runs headlessly and reports page errors and how runs ended. Add `--level 2` to unlock and play Coastal Watch Docks, `--level 3` for The Ironclad Bastion, or `--level 4` for The Hunter's Blockade. At ports the bot hires the Ship surgeon only below 60% HP (`SURGEON_BELOW`), then buys the first affordable item. It tags runs as `ai` with the git commit and appends them to `logs/run-summary.csv` and `logs/turn-by-turn.csv`, and rewrites `logs/latest-test-report.md` (the `logs/` folder is gitignored). The CSV columns come from `runLogRows()` in the game, so change them there. Update its selectors if the markup changes. Playwright and Chromium are already installed on this machine.
- Zero page errors is the bar. The bot always plays a fresh save with no talents, so it is the Run 1 benchmark: roughly 4 to 9 in 10 runs should reach roll 30 and wins should be rare. If it wins most runs, Run 1 is too easy. After balance changes, also run the ranked ladder, for example `python tools/autoplay.py index.html 10 --meta hp=4,atk=4,arm=4 --logs <folder>` for Rank 12, and check it against the benchmark ladder above. If only 1 or 2 in 10 reach roll 30, it is too hard.
- This machine is Windows with PowerShell 5. Use `python`, not `python3`, and run commands one per line, since PowerShell 5 has no `&&`.
- Always use `git --no-pager` for log, diff, and show. Never run commands that open an interactive viewer or editor.
- Keep it one file unless it grows past roughly 1,500 lines. Then split into `index.html`, `styles.css`, and `game.js` with no build step.

## Success test

Send the link to 5 friends. Success means 3 of them start a second run without being asked.
