import sys, re, json, requests, uuid

SCRAPERAPI_KEY = "be007ce324af86370ea25d1dca53de0a"
MS_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

result = {"ok": False, "error": "Script nicht vollständig ausgeführt"}

def scraperapi(url, session_cookies=None, referer=None):
    """Holt URL via ScraperAPI mit JS-Rendering."""
    params = {
        "api_key": SCRAPERAPI_KEY,
        "url": url,
        "render": "true",
        "country_code": "de",
        "device_type": "desktop",
        "keep_headers": "true",
    }
    headers = {
        "User-Agent": MS_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
    }
    if referer:
        headers["Referer"] = referer
    return requests.get("http://api.scraperapi.com/", params=params, headers=headers, timeout=60)

try:
    # Schritt 1: Signup-Seite laden
    resp = scraperapi("https://signup.live.com/signup?lic=1&mkt=de-DE&uiflavor=web&id=38936")
    html = resp.text
    cookies = dict(resp.cookies)

    # Debug snippets
    snippets = {}

    # sFT suchen — alle möglichen Patterns
    sft = ""
    sft_patterns = [
        r'"sFT"\s*:\s*"([^"]{10,})"',
        r"'sFT'\s*:\s*'([^']{10,})'",
        r'"flowToken"\s*:\s*"([^"]{10,})"',
        r'name=["\']i0327["\']\s+value=["\']([^"\']{10,})["\']',
        r'value=["\']([^"\']{10,})["\']\s+name=["\']i0327["\']',
        r'sFT["\']?\s*[=:]\s*["\']([A-Za-z0-9+/=_\-\.]{20,})',
        r'"ppft"\s*:\s*"([^"]{10,})"',
        r'name=["\']PPFT["\']\s+value=["\']([^"\']{10,})["\']',
        r'value=["\']([^"\']{10,})["\']\s+name=["\']PPFT["\']',
    ]
    for pat in sft_patterns:
        m = re.search(pat, html, re.IGNORECASE)
        if m:
            sft = m.group(1)
            snippets["sft_pattern"] = pat
            break

    # canary
    canary = ""
    for pat in [r'"apiCanary"\s*:\s*"([^"]{10,})"', r'"canary"\s*:\s*"([^"]{10,})"']:
        m = re.search(pat, html, re.IGNORECASE)
        if m:
            canary = m.group(1)
            break

    # uaid
    uaid = ""
    for pat in [r'"uaid"\s*:\s*"([a-f0-9]{32})"', r'[?&]uaid=([a-f0-9]{32})']:
        m = re.search(pat, html, re.IGNORECASE)
        if m:
            uaid = m.group(1)
            break

    # ctx
    ctx = ""
    for pat in [
        r'"ctx"\s*:\s*"([^"]{10,})"',
        r'name=["\']ctx["\']\s+value=["\']([^"\']{10,})["\']',
        r'value=["\']([^"\']{10,})["\']\s+name=["\']ctx["\']',
    ]:
        m = re.search(pat, html, re.IGNORECASE)
        if m:
            ctx = m.group(1)
            break

    # hpgid / scid
    hpgid = "200225"
    m = re.search(r'"hpgid"\s*:\s*(\d+)', html)
    if m: hpgid = m.group(1)

    scid = "100118"
    m = re.search(r'"scid"\s*:\s*(\d+)', html)
    if m: scid = m.group(1)

    # Wenn sFT leer — zeig HTML Bereich wo $Config sein sollte
    if not sft:
        m_cfg = re.search(r'\$Config', html)
        if m_cfg:
            snippets["config_area"] = html[m_cfg.start():m_cfg.start()+500]
        snippets["html_start"] = html[:1000]
        snippets["html_mid"] = html[5000:6000]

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
        "debug": snippets,
    }

except Exception as e:
    result = {"ok": False, "error": str(e)}

with open("tokens_result.json", "w") as f:
    json.dump(result, f, indent=2)

print(json.dumps(result, indent=2))
sys.exit(0)
