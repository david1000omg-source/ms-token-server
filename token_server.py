"""
MS Token Server – läuft auf Render.com (free)
Endpoint: GET /tokens → gibt sFT, canary, uaid, cookies als JSON zurück
"""
import re, os, glob, subprocess
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

MS_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

def _find_chromium() -> str | None:
    """Sucht Chromium-Binary überall wo Playwright es hinlegen könnte."""
    patterns = [
        "/opt/render/.cache/ms-playwright/chromium*/chrome-linux64/chrome",
        "/opt/render/.cache/ms-playwright/chromium*/chrome",
        "/opt/render/.cache/ms-playwright/chromium_headless_shell*/chrome-headless-shell-linux64/chrome-headless-shell",
        "/opt/render/.cache/ms-playwright/chromium_headless_shell*/chrome-headless-shell",
        os.path.expanduser("~/.cache/ms-playwright/chromium*/chrome-linux64/chrome"),
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell*/chrome-headless-shell-linux64/chrome-headless-shell"),
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        "/usr/bin/google-chrome",
    ]
    for pat in patterns:
        matches = sorted(glob.glob(pat))
        if matches:
            return matches[-1]
    return None

@app.get("/")
async def root():
    chrome = _find_chromium()
    return {"status": "ok", "chromium": chrome or "not found"}

@app.get("/tokens")
async def get_tokens():
    try:
        from playwright.async_api import async_playwright

        chrome_path = _find_chromium()
        launch_kwargs = dict(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-blink-features=AutomationControlled",
                "--lang=de-DE",
                "--single-process",
            ],
        )
        if chrome_path:
            launch_kwargs["executable_path"] = chrome_path

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(**launch_kwargs)
            ctx = await browser.new_context(
                user_agent=MS_UA,
                locale="de-DE",
                viewport={"width": 1280, "height": 800},
            )
            page = await ctx.new_page()

            await page.goto(
                "https://signup.live.com/signup?lic=1&mkt=de-DE",
                wait_until="networkidle",
                timeout=30000,
            )

            try:
                await page.wait_for_function(
                    "() => typeof window.$Config !== 'undefined' && window.$Config.sFT",
                    timeout=12000,
                )
            except Exception:
                pass

            config = await page.evaluate("""() => {
                const c = window.$Config || {};
                return {
                    sFT:    c.sFT    || c.flowToken || '',
                    canary: c.apiCanary || '',
                    uaid:   c.uaid   || '',
                    hpgid:  String(c.hpgid  || '200225'),
                    scid:   String(c.scid   || '100118'),
                };
            }""")

            if not config.get("uaid"):
                html = await page.content()
                m = re.search(r'[?&]uaid=([a-f0-9]{32})', html, re.IGNORECASE)
                if m:
                    config["uaid"] = m.group(1)

            raw_cookies = await ctx.cookies()
            cookies = {c["name"]: c["value"] for c in raw_cookies}
            await browser.close()

        config["cookies"] = cookies
        config["ok"] = True
        config["chromium_used"] = chrome_path or "default"
        return JSONResponse(content=config)

    except Exception as e:
        chrome = _find_chromium()
        return JSONResponse(content={
            "ok": False,
            "error": str(e),
            "chromium_found": chrome or "none",
        }, status_code=500)
