import sys, re, json, requests

SCRAPERAPI_KEY = "be007ce324af86370ea25d1dca53de0a"

result = {"ok": False, "error": "Script nicht vollständig ausgeführt"}

try:
    # ScraperAPI mit render=true — führt JS aus wie ein echter Browser
    resp = requests.get(
        "http://api.scraperapi.com/",
        params={
            "api_key": SCRAPERAPI_KEY,
            "url": "https://signup.live.com/signup?lic=1&mkt=de-DE",
            "render": "true",
            "country_code": "de",
            "device_type": "desktop",
        },
        timeout=60,
    )
    html = resp.text

    # sFT aus HTML extrahieren — viele Patterns weil MS verschiedene Formate nutzt
    sft = ""
    for pattern in [
        r'"sFT"\s*:\s*"([^"]{10,})"',
        r"'sFT'\s*:\s*'([^']{10,})'",
        r'"flowToken"\s*:\s*"([^"]{10,})"',
        r"'flowToken'\s*:\s*'([^']{10,})'",
        r'name=["\']i0327["\']\s+value=["\']([^"\']{10,})["\']',
        r'value=["\']([^"\']{10,})["\']\s+name=["\']i0327["\']',
        r'sFT["\']?\s*[=:]\s*["\']([^"\'&\s]{10,})',
    ]:
        m = re.search(pattern, html, re.IGNORECASE)
        if m:
            sft = m.group(1)
            break

    # ctx aus HTML
    ctx = ""
    for pattern in [
        r'"ctx"\s*:\s*"([^"]{10,})"',
        r"'ctx'\s*:\s*'([^']{10,})'",
        r'name=["\']ctx["\']\s+value=["\']([^"\']{10,})["\']',
        r'value=["\']([^"\']{10,})["\']\s+name=["\']ctx["\']',
    ]:
        m = re.search(pattern, html, re.IGNORECASE)
        if m:
            ctx = m.group(1)
            break

    # canary
    canary = ""
    for pattern in [
        r'"apiCanary"\s*:\s*"([^"]+)"',
        r"'apiCanary'\s*:\s*'([^']+)'",
        r'"canary"\s*:\s*"([^"]+)"',
    ]:
        m = re.search(pattern, html)
        if m:
            canary = m.group(1)
            break

    # uaid
    uaid = ""
    for pattern in [
        r'"uaid"\s*:\s*"([a-f0-9]{32})"',
        r"'uaid'\s*:\s*'([a-f0-9]{32})'",
        r'[?&]uaid=([a-f0-9]{32})',
    ]:
        m = re.search(pattern, html, re.IGNORECASE)
        if m:
            uaid = m.group(1)
            break

    # hpgid / scid
    hpgid = "200225"
    m = re.search(r'"hpgid"\s*:\s*(\d+)', html)
    if m:
        hpgid = m.group(1)

    scid = "100118"
    m = re.search(r'"scid"\s*:\s*(\d+)', html)
    if m:
        scid = m.group(1)

    # Cookies aus Response
    cookies = dict(resp.cookies)

    # Debug: erste 3000 Zeichen HTML für Analyse
    html_snippet = html[:3000]

    result = {
        "ok": True,
        "sFT": sft,
        "canary": canary,
        "uaid": uaid,
        "ctx": ctx,
        "hpgid": hpgid,
        "scid": scid,
        "cookies": cookies,
        "html_len": len(html),
        "status_code": resp.status_code,
        "html_snippet": html_snippet,
    }

except Exception as e:
    result = {"ok": False, "error": str(e)}

# IMMER JSON schreiben
with open("tokens_result.json", "w") as f:
    json.dump(result, f)

print(json.dumps(result, indent=2))

import sys
sys.exit(0)
