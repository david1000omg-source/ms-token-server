import sys, re, json, requests
from playwright.sync_api import sync_playwright

callback_url = sys.argv[1]

MS_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--lang=de-DE"],
        )
        ctx = browser.new_context(user_agent=MS_UA, locale="de-DE")
        page = ctx.new_page()
        page.goto("https://signup.live.com/signup?lic=1&mkt=de-DE", wait_until="networkidle", timeout=30000)

        try:
            page.wait_for_function(
                "() => typeof window.$Config !== 'undefined' && window.$Config.sFT",
                timeout=12000,
            )
        except Exception:
            pass

        config = page.evaluate("""() => {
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
            html = page.content()
            m = re.search(r'[?&]uaid=([a-f0-9]{32})', html, re.IGNORECASE)
            if m:
                config["uaid"] = m.group(1)

        cookies = {c["name"]: c["value"] for c in ctx.cookies()}
        browser.close()

    config["cookies"] = cookies
    config["ok"] = True

except Exception as e:
    config = {"ok": False, "error": str(e)}

requests.post(callback_url, json=config, timeout=10)
print(json.dumps(config, indent=2))
