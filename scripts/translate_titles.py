"""Give Armenian event titles Russian and English versions.

1. If the title already has a Latin or Cyrillic part ("Վոնկա | Wonka"), use that part.
2. Otherwise translate with the free MyMemory API (api.mymemory.translated.net),
   once per title: results are cached in data/translations_cache.json, so the
   daily refresh only sends titles it hasn't seen before.
The original Armenian title is always kept for the Armenian version of the app.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx

CACHE = Path(__file__).resolve().parents[1] / "data" / "translations_cache.json"
API = "https://api.mymemory.translated.net/get"
CONTACT = "evarda17@users.noreply.github.com"  # MyMemory allows a higher free quota with a contact address
ARM = re.compile(r"[\u0530-\u058F]")
CYR = re.compile(r"[\u0400-\u04FF]")
LAT = re.compile(r"[A-Za-z]")


def _parts(title: str) -> list[str]:
    return [p.strip(" «»\"'") for p in re.split(r"\s*[|/]\s*", title) if p.strip()]


def _from_parts(title: str) -> dict:
    out = {}
    for p in _parts(title):
        if ARM.search(p):
            continue
        if CYR.search(p) and "ru" not in out:
            out["ru"] = p
        elif LAT.search(p) and "en" not in out:
            out["en"] = p
    return out


def _translate(client: httpx.Client, text: str, target: str) -> str | None:
    try:
        r = client.get(API, params={"q": text[:450], "langpair": f"hy|{target}", "de": CONTACT}, timeout=20)
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    if str(data.get("responseStatus")) != "200":
        return None
    t = (data.get("responseData") or {}).get("translatedText") or ""
    if not t or ARM.search(t) or "MYMEMORY WARNING" in t.upper():
        return None
    return t.strip()


def add_translations(events: list[dict], max_new: int = 400) -> int:
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    sent = 0
    with httpx.Client(headers={"User-Agent": "BoredInYerevan/0.1 (github.com/evarda17/boston-bored)"}) as client:
        for e in events:
            orig = e["title"].get("hy") or e["title"].get("en", "")
            if not ARM.search(orig):
                continue
            e["title"]["hy"] = orig
            got = dict(_from_parts(orig))
            cached = cache.get(orig, {})
            for lang in ("ru", "en"):
                if lang in got:
                    continue
                if lang in cached:
                    got[lang] = cached[lang]
                elif sent < max_new:
                    sent += 1
                    t = _translate(client, orig, lang)
                    time.sleep(0.5)
                    if t:
                        got[lang] = cached[lang] = t
            cache[orig] = cached
            if "en" in got:
                e["title"]["en"] = got["en"]
            if "ru" in got:
                e["title"]["ru"] = got["ru"]
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True))
    return sent
