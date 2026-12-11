"""Headless smoke test for Pirate Dice.

Usage: python tools/autoplay.py index.html [runs]
Plays full runs by clicking the roll button and the first sensible option
in every overlay. Prints how each run ended and any page errors.
Requires: pip install playwright && playwright install chromium
"""
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

ROLL = "#roll"          # roll button
OVERLAY_TITLE = ".ov h2"  # title of the open overlay
OVERLAY_BTNS = ".ov button:not([disabled])"
END_TITLES = ("Lost at sea", "Admiral defeated!")  # update if end screens are renamed
TIER_LABELS = ".ov .cd .tier"  # rarity band on each draft card
TIERS = ("Common", "Uncommon", "Rare", "Legendary", "Mythic")
BOSS_TITLE = "Navy Admiral"  # combat title of the roll-30 boss
RUN_SECONDS = 600  # wall-clock cap per run so a stalled browser can never hang the test


def play(browser, url):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(15000)
    started = time.time()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_timeout(400)
    page.click(OVERLAY_BTNS)  # start screen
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
        title_el = page.query_selector(OVERLAY_TITLE)
        if title_el:
            title = title_el.inner_text()
            boss = boss or title == BOSS_TITLE
            if title in END_TITLES:
                result = title + " | " + page.inner_text("#hud").replace("\n", " ")
                break
            btns = page.query_selector_all(OVERLAY_BTNS)
            if not btns:
                continue
            for label in page.query_selector_all(TIER_LABELS):
                name = label.inner_text().strip().title()
                if name in seen:
                    seen[name] += 1
            if title == "Port":
                buys = [b for b in btns if "Weigh" not in b.inner_text()]
                (buys[0] if buys else btns[-1]).click()
            elif title == "The Bones":
                pot = page.inner_text("#pp")
                m = re.search(r"(\d+)", pot)
                stop = "Busted" in pot or (m and int(m.group(1)) >= 24)
                (btns[-1] if stop else btns[0]).click()
            else:
                btns[0].click()
            continue
        roll = page.query_selector(ROLL)
        if roll and roll.is_enabled():
            roll.click()
    if result == "timed out":
        # say where the run stalled: open overlay title, board log, and combat log if any
        state = page.evaluate("""() => [
            document.querySelector('.ov h2')?.innerText || 'no overlay',
            document.querySelector('#log')?.textContent || '',
            document.querySelector('#bl')?.textContent || '',
            'roll ' + (document.querySelector('#roll')?.disabled ? 'disabled' : 'enabled'),
        ].join(' | ')""")
        result += " | " + state
    page.close()
    return result, errors, seen, boss


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "index.html").resolve()
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    total_errors = 0
    reached = won = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for i in range(runs):
            result, errors, seen, boss = play(browser, path.as_uri())
            total_errors += len(errors)
            reached += boss
            won += result.startswith(END_TITLES[1])
            print(f"run {i + 1}: {result}", flush=True)
            print("  cards offered: " + ", ".join(f"{k} {v}" for k, v in seen.items()))
            for e in errors:
                print("  ERROR:", e)
        browser.close()
    print(f"reached boss: {reached}/{runs}, won: {won}/{runs}")
    print(f"page errors: {total_errors}")
    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
