"""Headless smoke test for Pirate Dice.

Usage: python tools/autoplay.py index.html [runs]
Plays full runs by clicking the roll button and the first sensible option
in every overlay. Prints how each run ended and any page errors.
Requires: pip install playwright && playwright install chromium
"""
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROLL = "#roll"          # roll button
OVERLAY_TITLE = ".ov h2"  # title of the open overlay
OVERLAY_BTNS = ".ov button:not([disabled])"
END_TITLES = ("Lost at sea", "Admiral defeated!")  # update if end screens are renamed


def play(browser, url):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_timeout(400)
    page.click(OVERLAY_BTNS)  # start screen
    speed = page.query_selector("#spd")
    if speed:
        speed.click()
    result = "timed out"
    for _ in range(6000):
        page.wait_for_timeout(50)
        title_el = page.query_selector(OVERLAY_TITLE)
        if title_el:
            title = title_el.inner_text()
            if title in END_TITLES:
                result = title + " | " + page.inner_text("#hud").replace("\n", " ")
                break
            btns = page.query_selector_all(OVERLAY_BTNS)
            if not btns:
                continue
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
    page.close()
    return result, errors


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "index.html").resolve()
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    total_errors = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for i in range(runs):
            result, errors = play(browser, path.as_uri())
            total_errors += len(errors)
            print(f"run {i + 1}: {result}")
            for e in errors:
                print("  ERROR:", e)
        browser.close()
    print(f"page errors: {total_errors}")
    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
