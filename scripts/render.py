#!/usr/bin/env python3
"""Screenshot a built paper: both tabs, light and dark, plus any page errors.

    python render.py paper.html [-o shots/] [--width 1100]

Optional helper for checking a paper by eye. Needs Playwright with Chromium
(`pip install playwright && playwright install chromium`, or an existing Chrome).
Opens the page offline, so a failed request means the paper is not self-contained.
"""
import argparse
import asyncio
import sys
from pathlib import Path


async def run(html: Path, outdir: Path, width: int) -> int:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("playwright is not installed: pip install playwright && playwright install chromium")
        return 2
    outdir.mkdir(parents=True, exist_ok=True)
    problems = []
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch()
        except Exception:
            browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for scheme in ("light", "dark"):
            ctx = await browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme, offline=True)
            page = await ctx.new_page()
            page.on("requestfailed", lambda r: problems.append(f"request failed: {r.url[:120]}"))
            page.on("pageerror", lambda e: problems.append(f"page error: {str(e)[:200]}"))
            await page.goto(html.resolve().as_uri())
            await page.wait_for_timeout(400)
            await page.add_style_tag(content=".bar{position:static!important} *{animation:none!important;transition:none!important}")
            await page.screenshot(path=str(outdir / f"paper-{scheme}.png"), full_page=True)
            await page.click("#tab-sources")
            await page.wait_for_timeout(300)
            await page.screenshot(path=str(outdir / f"sources-{scheme}.png"), full_page=True)
            await ctx.close()
        await browser.close()
    for f in sorted(outdir.glob("*.png")):
        print(f"wrote {f}")
    for msg in dict.fromkeys(problems):
        print(f"PROBLEM  {msg}")
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", type=Path)
    ap.add_argument("-o", "--outdir", type=Path, default=Path("shots"))
    ap.add_argument("--width", type=int, default=1100)
    a = ap.parse_args()
    return asyncio.run(run(a.html, a.outdir, a.width))


if __name__ == "__main__":
    sys.exit(main())
