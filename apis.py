#!/usr/bin/env python3
"""apis.py — the 4th finder: FREE public APIs (from public-apis/public-apis, ~1,400 APIs), checked to answer.

Same file in RepoSommelier, MCPSommelier and SkillSommelier. kit.py, solutions.py and bottleneck.py use it as the
kind «api» (🌐) next to 📦 repos, 🔌 connectors and 🎓 skills.

    python3 apis.py "weather forecast"            # best free APIs for that, no key first
    python3 apis.py "youtube video" --json
    python3 apis.py "exchange rates" --no-key     # only APIs that need no key at all

How it scores: words of your need in the API's name (×3), description (×2) and category (×2); +8 if it needs no key,
+3 HTTPS, +2 CORS. The sponsored block at the top of the list is skipped. The list is cached for 7 days.
Read-only: it never calls the APIs except a quick «is it alive?» request when --check is used (kit.py does that).
"""
import argparse, json, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "data" / "public-apis.json"
RAW = "https://raw.githubusercontent.com/public-apis/public-apis/master/README.md"
ROW = re.compile(r"^\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|")
STOP = set("the a an of to and or for with free api apis your my in on by from que de la el los las un una para con".split())


def load(max_age_days=7):
    try:
        if CACHE.exists() and time.time() - CACHE.stat().st_mtime < max_age_days * 86400:
            return json.loads(CACHE.read_text())
    except Exception:
        pass
    txt = urllib.request.urlopen(urllib.request.Request(RAW, headers={"User-Agent": "apis.py"}), timeout=60).read().decode("utf-8", "ignore")
    apis, cat, started = [], "", False
    for ln in txt.splitlines():
        if ln.startswith("### "):
            cat = ln[4:].strip()
            started = started or (cat.lower() == "animals")     # the real list starts at «Animals»; before it: sponsors
            continue
        if not started:
            continue
        m = ROW.match(ln)
        if m:
            name, url, desc, auth, https, cors = (x.strip() for x in m.groups())
            apis.append({"name": name, "url": url, "desc": desc, "auth": auth.strip("`") or "No", "https": https,
                         "cors": cors, "category": cat})
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(apis, ensure_ascii=False))
    return apis


def words(t):
    return [w for w in re.findall(r"[a-z0-9]{3,}", t.lower()) if w not in STOP]


def search(need, top=8, no_key=False):
    ws = words(need)
    out = []
    for a in load():
        if no_key and a["auth"].lower() != "no":
            continue
        n, d, c = a["name"].lower(), a["desc"].lower(), a["category"].lower()
        hit = sum(3 * (w in n) + 2 * (w in d) + 2 * (w in c) for w in ws)
        if hit == 0:
            continue
        sc = min(100, 30 + hit * 6 + (8 if a["auth"].lower() == "no" else 0) + (3 if a["https"].lower() == "yes" else 0)
                 + (2 if a["cors"].lower() == "yes" else 0))
        out.append(dict(a, score=sc))
    return sorted(out, key=lambda x: -x["score"])[:top]


def alive(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 apis.py"}, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status < 500
    except urllib.error.HTTPError as e:
        return e.code in (401, 403, 405, 429) or e.code < 500     # it answers (maybe it wants a key)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("need")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--no-key", action="store_true", help="only APIs that need no key")
    ap.add_argument("--check", action="store_true", help="check that each one answers")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = search(a.need, a.top, a.no_key)
    if a.check:
        for r in rows:
            r["alive"] = alive(r["url"])
    if a.json:
        print(json.dumps({"ranking": rows}, ensure_ascii=False, indent=1)); return
    print(f"| API | Pts | Llave | Categoría | Qué hace |\n|---|---|---|---|---|")
    for r in rows:
        print(f"| [{r['name']}]({r['url']}){' ✔' if r.get('alive') else ' ✘' if r.get('alive') is False else ''} | {r['score']} | "
              f"{'no' if r['auth'].lower() == 'no' else r['auth']} | {r['category']} | {r['desc'][:90]} |")


if __name__ == "__main__":
    main()
