"""
MS Token Server – läuft auf Render.com (free)
Endpoint: GET /tokens → gibt sFT, canary, uaid, cookies als JSON zurück
"""
import re, os, subprocess, sys
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

def _install_chromium():
    """Installiert Chromium zur Laufzeit falls nötig."""
    try:
        result = subprocess.run(
            ["playwright", "install", "chromium"],
            capture_output=True, text=True, timeout=120
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Chromium beim Start installieren
    ok, log = _install_chromium()
    print(f"Chromium install: {'OK' if ok else 'FAIL'}\n{log}")
    yield

app = FastAPI(lifespan=lifespan)

MS_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

@app.get("/")
async def root():
    return {"status": "ok"}

@app.get("/tokens")
async def get_tokens():
    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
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
        return JSONResponse(content=config)

    except Exception as e:
        return JSONResponse(content={"ok": False, "error": str(e)}, status_code=500)
