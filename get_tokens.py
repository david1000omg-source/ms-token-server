import sys, re, json
from playwright.sync_api import sync_playwright

MS_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# ScraperAPI Proxy — umgeht PerimeterX Bot-Detection
SCRAPERAPI_KEY = "be007ce324af86370ea25d1dca53de0a"
PROXY = {
    "server": "http://proxy.scraperapi.com:8080",
    "username": "scraperapi",
    "password": SCRAPERAPI_KEY,
}

result = {"ok": False, "error": "Script nicht vollständig ausgeführt"}
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--lang=de-DE",
            ],
            proxy=PROXY,
        )
        browser_ctx = browser.new_context(
            user_agent=MS_UA,
            locale="de-DE",
            viewport={"width": 1280, "height": 800},
        )
        page = browser_ctx.new_page()

        page.goto(
            "https://signup.live.com/signup?lic=1&mkt=de-DE",
            wait_until="networkidle",
            timeout=30000,
        )

        try:
            page.wait_for_function(
                "() => typeof window.$Config !== 'undefined' && window.$Config.sFT",
                timeout=12000,
            )
        except Exception:
            pass

        config_data = page.evaluate("""() => {
            const c = window.$Config || {};
            return {
                sFT:    c.sFT    || c.flowToken || '',
                canary: c.apiCanary || '',
                uaid:   c.uaid   || '',
                hpgid:  String(c.hpgid  || '200225'),
                scid:   String(c.scid   || '100118'),
            };
        }""")

        if not config_data.get("uaid"):
            html = page.content()
            m = re.search(r'[?&]uaid=([a-f0-9]{32})', html, re.IGNORECASE)
            if m:
                config_data["uaid"] = m.group(1)

        raw_cookies = browser_ctx.cookies()
        cookies = {c["name"]: c["value"] for c in raw_cookies}
        browser.close()

    config_data["cookies"] = cookies
    config_data["ok"] = True
    result = config_data

except Exception as e:
    result = {"ok": False, "error": str(e)}

# IMMER JSON schreiben — auch bei Fehler (Artifact-Upload braucht die Datei)
with open("tokens_result.json", "w") as f:
    json.dump(result, f)

# Stdout für debugging
print(json.dumps(result, indent=2))

# Exit 0 erzwingen damit GitHub Job als success gilt
# (Bot prüft ok:true/false im JSON selbst)
import sys
sys.exit(0)
