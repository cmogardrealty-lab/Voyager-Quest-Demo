"""Headless smoke test for Pirate Dice.

Usage: python tools/autoplay.py index.html [runs] [--meta hp=3,atk=3,arm=2] [--level 2|3|4|5|6] [--logs DIR]
  --meta  start every run with these Talent Track ranks (doubloons 0), to test a grown Captain.
          Without it every run is a fresh save: the Run 1 benchmark.
  --level 2  unlock and play Level 2 (Coastal Watch Docks, 300 tiles). Default: Level 1.
  --level 3  unlock and play Level 3 (The Ironclad Bastion, 40-tile ring, Executioner ambush after roll 15).
  --level 4  unlock and play Level 4 (The Hunter's Blockade, 40-tile ring, Lieutenant after roll 15, Navy patrols spread).
  --level 5  unlock and play Level 5 (The Forked Straits, 3 lanes between 2 Harbor Gates, Gatekeeper after roll 15).
             At each Harbor Gate the bot picks a random lane, so every lane gets played.
  --level 6  unlock and play Level 6 (The Maelstrom, 360-tile spiral sprint, Phantom Helmsman at tile 180, The Draug in the Eye at 360).
  --logs  write the log files to DIR instead of logs/ (useful when batches run side by side).
Plays full runs by clicking the roll button and the first sensible option
in every overlay. Prints how each run ended and any page errors.
Each run is tagged as an AI run, and the game's run log (window.__RUN_LOG__) is saved to logs/:
  logs/run-summary.csv      one row per run (appended)
  logs/turn-by-turn.csv     one row per roll (appended)
  logs/latest-test-report.md  this batch in plain language (overwritten)
Requires: pip install playwright && playwright install chromium
"""
import csv
import datetime
import json
import random
import pathlib
import re
import subprocess
import sys
import time
from collections import Counter

from playwright.sync_api import Error as PWError, sync_playwright

ROLL = "#roll"          # roll button
OVERLAY_BTNS = ".ov button:not([disabled])"
END_TITLES = ("Lost at sea", "Admiral defeated!", "Harbor Guard Captain defeated!", "Warden Halberd defeated!", "Captain Chaloner Ogle defeated!", "Calico Jack defeated!", "The Draug defeated!")  # update if end screens are renamed
TIERS = ("Common", "Uncommon", "Rare", "Legendary", "Mythic")
BOSS_TITLES = ("Navy Admiral", "Harbor Guard Captain", "Warden Halberd", "Captain Chaloner Ogle", "Calico Jack", "The Draug")  # combat titles of the level bosses
SURGEON_BELOW = 0.6  # the bot hires the Ship surgeon only below this share of max HP
RUN_SECONDS = 600  # wall-clock cap per run so a stalled browser can never hang the test
LOGS = pathlib.Path(__file__).resolve().parent.parent / "logs"


def build_tag():
    """Short git commit, with -dirty when index.html has uncommitted changes."""
    try:
        root = pathlib.Path(__file__).resolve().parent.parent
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "index.html"], cwd=root, capture_output=True, text=True).stdout.strip()
        return (sha or "unknown") + ("-dirty" if dirty else "")
    except OSError:
        return "unknown"


def tap(el):
    """Click, but let the main loop retry if the button moved or closed mid-animation, instead of crashing the test."""
    try:
        el.click(timeout=3000)
    except PWError:
        pass


def play(browser, url, build, meta=None, level=1):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(15000)
    page.add_init_script(f"window.__TESTER_MODE__='ai';window.__BUILD__={json.dumps(build)};")
    # always start from this save, and clear saved run logs: the game unlocks the next level from a win in them on load,
    # so a win left over from an earlier run would otherwise switch the level mid-batch
    unlock = {"u2": 1, "u3": int(level >= 3), "u4": int(level >= 4), "u5": int(level >= 5), "u6": int(level >= 6), "sel": level} if level > 1 else {}
    save = json.dumps({"v": 6, "d": 0, **(meta or {}), **unlock})
    page.add_init_script(f"try{{localStorage.setItem('pdl-meta-v1',{json.dumps(save)});localStorage.removeItem('pdl-run-logs-v1')}}catch(e){{}}")
    started = time.time()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_timeout(400)
    page.click(OVERLAY_BTNS)  # start screen
    for _ in range(4):  # a level intro (Levels 3 to 6) and the first Harbor Gate (Level 5) can open over the board: dismiss it before touching the speed toggle
        page.wait_for_timeout(300)
        if not page.query_selector(".ov"):
            break
        page.click(OVERLAY_BTNS)
    speed = page.query_selector("#spd")
    if speed:
        speed.click()
    result = "timed out"
    seen = dict.fromkeys(TIERS, 0)
    boss = False
    for _ in range(6000):
        if time.time() - started > RUN_SECONDS:
            break
        page.wait_for_timeout(50)
        try:  # an overlay can close between reading it and acting on it: just look again next tick
            # read the title and the buttons from the same overlay (the topmost one). Reading them with separate page-wide
            # queries let a duel's title pair with the end screen's buttons when the game swapped them in between, so the bot
            # tapped through "Lost at sea", bought talents in the chest and sailed a second voyage in the same page.
            ovs = page.query_selector_all(".ov")
            ov = ovs[-1] if ovs else None
            title_el = ov.query_selector("h2") if ov else None
            if title_el:
                title = title_el.inner_text()
                boss = boss or title in BOSS_TITLES
                if title in END_TITLES:
                    result = title + " | " + page.inner_text("#hud").replace("\n", " ")
                    break
                if title == "Captain's chest":  # only reachable past an end screen: never buy talents or start a second voyage
                    result = "missed the end screen | " + page.inner_text("#hud").replace("\n", " ")
                    break
                btns = ov.query_selector_all("button:not([disabled])")
                if not btns:
                    continue
                for label in ov.query_selector_all(".cd .tier"):
                    name = label.inner_text().strip().title()
                    if name in seen:
                        seen[name] += 1
                if title == "Port":
                    # Ship surgeon can be hired again and again, so only heal while below SURGEON_BELOW of max HP
                    hp = re.search(r"HP (\d+) / (\d+)", ov.inner_text())
                    hurt = hp and int(hp.group(1)) < SURGEON_BELOW * int(hp.group(2))
                    buys = [b for b in btns if "Weigh" not in b.inner_text() and (hurt or "Ship surgeon" not in b.inner_text())]
                    tap(buys[0] if buys else btns[-1])
                elif title.startswith("Harbor Gate"):
                    tap(random.choice(btns))  # Level 5 lane choice: random, so every lane gets played
                elif title == "The Bones":
                    pot = page.inner_text("#pp")
                    m = re.search(r"(\d+)", pot)
                    stop = "Busted" in pot or (m and int(m.group(1)) >= 24)
                    tap(btns[-1] if stop else btns[0])
                else:
                    tap(btns[0])
                continue
            roll = page.query_selector(ROLL)
            if roll and roll.is_enabled():
                tap(roll)
        except PWError:
            continue
    if result == "timed out":
        # say where the run stalled: open overlay title, board log, and combat log if any
        state = page.evaluate("""() => [
            document.querySelector('.ov h2')?.innerText || 'no overlay',
            document.querySelector('#log')?.textContent || '',
            document.querySelector('#bl')?.textContent || '',
            'roll ' + (document.querySelector('#roll')?.disabled ? 'disabled' : 'enabled'),
        ].join(' | ')""")
        result += " | " + state
    # pull the game's own run log; a stalled run is closed out as TIMEOUT
    rows = page.evaluate("""stall => {
        const L = window.__RUN_LOG__;
        if (!L) return null;
        if (!L.result) { L.result = 'TIMEOUT'; L.shortcomings = ['Autoplay stalled: ' + stall]; }
        return runLogRows(L);
    }""", result)
    if rows:
        rows["summary"]["Page Errors"] = max(int(rows["summary"]["Page Errors"] or 0), len(errors))
    page.close()
    return result, errors, seen, boss, rows


def main():
    global LOGS
    args, meta, level = [], None, 1
    it = iter(sys.argv[1:])
    for a in it:
        if a == "--meta":
            meta = {k: int(v) for k, v in (x.split("=") for x in next(it).split(","))}
        elif a == "--level":
            level = int(next(it))
        elif a == "--logs":
            LOGS = pathlib.Path(next(it)).resolve()
        else:
            args.append(a)
    path = pathlib.Path(args[0] if args else "index.html").resolve()
    runs = int(args[1]) if len(args) > 1 else 5
    total_errors = 0
    reached = won = 0
    build = build_tag()
    logged = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for i in range(runs):
            result, errors, seen, boss, rows = play(browser, path.as_uri(), build, meta, level)
            if rows:
                logged.append(rows)
                save_rows(rows)
            total_errors += len(errors)
            reached += boss
            won += result.startswith(END_TITLES[1:])
            print(f"run {i + 1}: {result}", flush=True)
            print("  cards offered: " + ", ".join(f"{k} {v}" for k, v in seen.items()))
            for e in errors:
                print("  ERROR:", e)
        browser.close()
    print(f"reached boss: {reached}/{runs}, won: {won}/{runs}")
    print(f"page errors: {total_errors}")
    write_report(logged, runs, build, meta, level)
    print(f"logs: {LOGS / 'run-summary.csv'}, {LOGS / 'turn-by-turn.csv'}, {LOGS / 'latest-test-report.md'}")
    sys.exit(1 if total_errors else 0)


def append_csv(name, rows):
    """Append rows to logs/<name>. If the columns changed since the file was started, the old file is kept aside."""
    if not rows:
        return
    LOGS.mkdir(exist_ok=True)
    f = LOGS / name
    cols = list(rows[0].keys())
    if f.exists():
        with f.open(newline="", encoding="utf-8") as fh:
            head = next(csv.reader(fh), None)
        if head != cols:
            f.rename(f.with_name(f.stem + "-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + f.suffix))
    new = not f.exists()
    with f.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        if new:
            w.writeheader()
        w.writerows(rows)


def save_rows(rows):
    append_csv("run-summary.csv", [rows["summary"]])
    append_csv("turn-by-turn.csv", rows["turns"])


def tally(items, n):
    """Group notes that differ only in their numbers, most common first."""
    groups = Counter(re.sub(r"(?<!\d)\d+(?![\d%])", "N", x) for x in items if x)
    return [f"- {k}: {v} of {n} run{'s' if n != 1 else ''}" for k, v in groups.most_common()] or ["- Nothing to note."]


def write_report(logged, runs, build, meta=None, level=1):
    LOGS.mkdir(exist_ok=True)
    S = [r["summary"] for r in logged]
    n = len(S)
    wins = sum(s["Result"] == "WIN" for s in S)
    boss = sum(s.get("Reached Boss") == "yes" for s in S)
    boss_name = {2: "Harbor Guard Captain", 3: "Warden Halberd", 4: "Captain Chaloner Ogle", 5: "Calico Jack", 6: "The Draug"}.get(level, "Admiral")
    the_boss = boss_name if boss_name.startswith("The ") else "the " + boss_name
    errs = sum(int(s["Page Errors"] or 0) for s in S)
    avg = lambda k: round(sum(float(s[k] or 0) for s in S) / n, 1) if n else 0
    deaths = Counter()
    for r in logged:
        for t in r["turns"]:
            for note in t["Auto Engine Notes"].split("; "):
                if note.startswith("Killed by"):
                    deaths[note[len("Killed by "):]] += 1
    good = [x for s in S for x in s["Auto Strengths"].split("; ")]
    bad = [x for s in S for x in s["Auto Shortcomings"].split("; ")]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Autoplay test report",
        "",
        f"{now}, build {build}. Level {level}. {runs} AI run{'s' if runs != 1 else ''} "
        + (f"with talents {', '.join(f'{k} {v}' for k, v in meta.items())} (Captain's Rank {sum(meta.values())})." if meta
           else "on a fresh save (no talents), so this is the Run 1 benchmark."),
        "",
        "## Results",
        "",
        f"- Page errors: {errs}",
        f"- Reached {the_boss}: {boss} of {n}",
        f"- Beat {the_boss}: {wins} of {n}",
        f"- Average final roll: {avg('Final Roll')}" + ("" if level in (2, 6) else " of 30"),
        *([f"- Average final tile: {round(sum(int(str(s['Final Tile']).split(' ')[0] or 0) for s in S) / n, 1) if n else 0} of {360 if level == 6 else 300}"] if level in (2, 6) else []),
        f"- Average ending level: {avg('Ending Level')}",
        "",
        "## Where the engine ran well",
        "",
        *tally(good, n),
        "",
        "## Where it fell short",
        "",
        *tally(bad, n),
        "",
        "## What killed the Captain",
        "",
        *([f"- {k}: {v}" for k, v in deaths.most_common()] or ["- Nothing. Every run survived."]),
        "",
        "## Runs",
        "",
        "| Run ID | Result | Final roll | Level | HP | ATK | ARM | Gold | Errors |",
        "|---|---|---|---|---|---|---|---|---|",
        *[f"| {s['Run ID']} | {s['Result']} | {s['Final Roll']} | {s['Ending Level']} | {s['Ending HP']} | {s['Ending ATK']} | {s['Ending ARM']} | {s['Ending Gold']} | {s['Page Errors']} |" for s in S],
        "",
        "Turn-by-turn detail for every run is in turn-by-turn.csv, matched by Run ID.",
        "",
    ]
    if n < runs:
        lines.insert(4, f"Note: {runs - n} run{'s' if runs - n != 1 else ''} returned no run log, so the counts below cover {n}.\n")
    (LOGS / "latest-test-report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
