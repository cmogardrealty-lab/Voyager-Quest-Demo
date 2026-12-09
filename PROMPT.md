Read CLAUDE.md first. Then update the pirate dice prototype in index.html with the 5 changes below.

Keep intact: the 24-tile ring, the 30-roll countdown, the port shop, the tavern dice minigame, and the between-run doubloon upgrades. Do not add logos or extra screens.

Work in this order, one change at a time. After each change, run `python3 tools/autoplay.py index.html 5`, fix any page errors, and give me a one-line summary before moving on. Update the autoplay selectors and end-screen titles if you rename them. Migrate the existing localStorage save if any keys change.

## 1. Captain vs. enemy dueling (boarding actions)

- Replace the ship-vs-ship combat view with a gritty wooden ship deck or dockside stage where my Pirate Captain duels enemies face to face: rival pirates, Navy marines, cursed skeletons, and the Navy Admiral as the roll-30 boss.
- Rename stats for character combat: HP instead of Hull, Attack instead of Cannons, plus Armor and Crit %. Update the HUD, shop, events, and meta upgrades to match.
- Keep the sailing ship token on the main sea-chart board. Combat tiles are framed as boarding an enemy ship or raiding a cove.
- Reskin the upgrades for a duelist. Suggested mapping (keep the mechanics, adjust if a better fit appears):
  - Grapeshot to **Heavy Cutlass** (+% Attack)
  - Chain Shot to **Parry** (enemies deal % less damage)
  - Hot Shot to **Serrated Blade** (applies **Bleed** stacks that tick each round)
  - Ship's Surgeon to **Rum Flask** (heal % max HP each round)
  - Oak Planks to **Tough as Nails** (+max HP)
  - Iron Banding to **Iron Breastplate** (+Armor)
  - Keen Gunner to **Keen Eye** (+Crit %)
  - Broadside to **Twin Flintlocks** (extra shot every 3rd round)
  - Plunderers stays (+% gold)
  - Boarding Party to **Execute** (chance to finish enemies below a % HP threshold for bonus loot)
  - Weathered Crew to **Sea Legs** (storms deal % less damage)

## 2. Combat weight, pacing, and anchored feedback

- Slow 1x combat slightly so each strike is readable. Keep a working 2x toggle.
- Attacker lunges toward the target. The defender gets a white or red hit flash and a short recoil.
- Subtle screen shake on the combat modal for crits and heavy hits. A brief hit-stop pause (about 80 to 120 ms) on critical strikes.
- Anchor floating damage numbers and proc callouts ("-14", "CRIT -28", "BLEED +3") directly above the character taking damage, inside the combat container, so they never drift off-screen at any width.
- Show small icons for the Captain's active skills under the Captain in combat. Each icon lights up when that skill triggers.
- Respect prefers-reduced-motion by turning off shake, lunge, and hit-stop.

## 3. Gritty, dark nautical look

- Remove the bright cartoon beach and palm tree.
- Background: dark slate ocean (#0f172a and #1e293b) with weathered sea-chart grid lines.
- Modals: aged parchment (#e7dcc6) with dark ink borders and dark ink typography.
- Accents: muted crimson, iron, and aged brass.
- Icons: sharper, higher-contrast inline SVG (skulls, crossed cutlasses, flintlocks, compass rose, anchor). No emoji, no external images.

## 4. Five rarity tiers with weighted odds

- Replace the "New" and "Upgrade" tags on upgrade cards with 5 color-coded tiers: Common (iron/slate), Uncommon (sea green), Rare (deep steel blue), Legendary (aged gold), Mythic (crimson).
- Assign every upgrade a tier. Higher tiers are stronger versions or rarer effects. Show the tier as a labeled band on the card, not color alone.
- Weight the 1-of-3 drafts (level-up, port officer, treasure map). Common and Uncommon dominate early, with Rare showing up occasionally. Rare, Legendary, and Mythic odds rise with player level and with each port visit. Put the odds table in one constant near the top of the script so it is easy to tune, and add a comment with the starting values.
- A free player should see several Rares and usually at least one Legendary by the boss in a normal run. Mythic stays a rare thrill.

## 5. Clear wording and tile readability

- Rewrite every upgrade card, shop item, and mystery event with exact numbers, clear trigger conditions, and bolded keywords. Examples: "25% chance on hit to apply **2 Bleed**", "Every 3rd round, fire **Twin Flintlocks** for 140% Attack damage".
- Make every number in the text match the code exactly.
- Tapping any board tile shows a small label or tooltip with its name and what it does. Landing on a tile shows the same info briefly. It must work on touch, not just hover.

When all 5 are done, run the autoplay test with 10 runs and report: page errors, how many runs reached the boss, and how many won.
