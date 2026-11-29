#!/usr/bin/env python3
"""improve.py — recommendations you did NOT ask for: «the other day… we can improve it», «just in case», and ideas out of nothing.

Same file in RepoSommelier, MCPSommelier and SkillSommelier (next to kit.py, bottleneck.py and solutions.py).

    python3 improve.py                              # reads ../Claude/docs and ../Claude/herramientas if they exist
    python3 improve.py --notes ~/notas ~/proyecto   # your own notes, logs and docs
    python3 improve.py --top 3 --no-check           # short and fast (no GitHub checks): good for the start of a session
    python3 improve.py --json

What it looks at, without you asking
 1. THE OTHER DAY: things left pending in your dated notes («pendiente», «falta», «sin probar», «- [ ]», «bloqueado»)
    → «El otro día (date) quedó pendiente … We can pick it up with: solutions.py "…"».
 2. WHAT YOU USE: GitHub repos your notes point to. Archived or not updated in a year → «it was abandoned: switch it
    before it breaks» + the command that finds a free alternative.
 3. JUST IN CASE: problems that show up in your notes but you did not ask about (bottleneck.py) → the kit, ready.
 4. OLD SEARCHES: what you searched with the finders weeks ago → «there may be something better now».
 5. IDEAS OUT OF NOTHING: what was born on GitHub this week that touches YOUR topics (read from your notes), and
    combinations of two of your own tools you never tried together.
Read-only: it never installs, runs or changes anything.
"""
import argparse, datetime as dt, json, os, random, re, subprocess, sys, time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import bottleneck as bn   # noqa: E402

# Only lines that SAY something was left undone (an analysis that merely contains «falta» is not a pending task).
PENDING = re.compile(r"^\s*(?:[-*]\s*)?(?:\[ \]|pendiente|pendientes|falta(?:n)?(?: hacer| probar)?:|por hacer|todo:|sin probar|no probado)|"
                     r"\b(?:queda pendiente|qued[oó] pendiente|sin probar todav[ií]a|todav[ií]a no (?:se )?prob|est[aá] bloquead|sigue bloquead)\b", re.I)
DONE = re.compile(r"\[x\]|✅|hecho|listo|resuelto|terminado|completed|done", re.I)
DATE_IN_NAME = re.compile(r"(20\d\d-\d\d-\d\d)")
GH = re.compile(r"github\.com/([A-Za-z0-9][\w.-]+/[\w.-]+)")
TOPICS = {  # your topics: words that, if they show up a lot in your notes, mean you care about that
    "video": ["video", "videos", "shorts", "reels", "youtube", "tiktok"], "kubo": ["kubo", "animación", "animation", "2.5d", "personaje"],
    "dropshipping": ["dropshipping", "tienda", "shopify", "producto", "aliexpress"], "voz": ["voz", "voice", "tts", "doblaje"],
    "música": ["música", "music", "canción"], "3d": ["3d", "blender", "hunyuan"], "agentes": ["agente", "agentes", "agent", "muses", "buzón"],
    "scraping": ["scraping", "scraper", "crawl"], "automatización": ["automatiz", "automation", "workflow", "n8n"],
    "escuela": ["escuela", "uanl", "materia", "examen"],
}
TOPIC_EN = {"video": "video", "kubo": "animation character", "dropshipping": "ecommerce dropshipping", "voz": "text to speech voice",
            "música": "music generation", "3d": "3d generation", "agentes": "ai agents", "scraping": "web scraping",
            "automatización": "workflow automation", "escuela": "study learning"}


def default_notes():
    c = ROOT / "Claude"
    return [str(p) for p in (c / "docs", c / "herramientas", c / "CLAUDE.md") if p.exists()]


def files(paths):
    out = []
    for p in paths:
        p = Path(p).expanduser()
        out += [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in (".md", ".txt", ".log")
                                         and ".git" not in f.parts and "node_modules" not in f.parts]
    return out[:500]


def gh_search(q, per=30):
    r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={q}", "-f", f"per_page={per}", "-f", "sort=stars"],
                       capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout).get("items", []) if r.returncode == 0 else []
    except Exception:
        return []


def resolved():
    """Texts marked as solved with «bitacora.py resuelto»: pending items that contain them are not recommended again."""
    log = ROOT / "Claude" / "registros" / "errores.jsonl"
    try:
        return [json.loads(l)["texto"].lower()[:40] for l in log.read_text().splitlines()
                if l.strip() and json.loads(l).get("tipo") == "resuelto"]
    except Exception:
        return []


def pending(fs, today, min_days=2, top=4):
    out, seen = [], set()
    done = resolved()
    for f in fs:
        m = DATE_IN_NAME.search(f.name) or DATE_IN_NAME.search(str(f.parent))
        if not m:
            continue
        d = dt.date.fromisoformat(m.group(1))
        age = (today - d).days
        if age < min_days:
            continue
        for ln in f.read_text(errors="ignore").splitlines():
            s = ln.strip(" -*#|>\t")
            if 15 <= len(s) <= 220 and PENDING.search(ln) and not DONE.search(s) and not any(d in s.lower() for d in done):
                k = re.sub(r"\W+", " ", s.lower())[:70]
                if k in seen: continue
                seen.add(k)
                out.append({"date": str(d), "age": age, "file": f.name, "text": s})
    out.sort(key=lambda x: -x["age"])           # the oldest first: those are the ones that get forgotten
    return out[:top]


def stale_tools(fs, check=True, top=4):
    cnt = Counter()
    for f in fs:
        for r in GH.findall(f.read_text(errors="ignore")):
            r = r.rstrip(".").removesuffix(".git")
            if r.count("/") == 1 and not r.lower().startswith(("sanmiguelyt955/", "orgs/", "apps/")):
                cnt[r] += 1
    out = []
    if not check:
        return out, len(cnt)
    for r, n in cnt.most_common(18):           # the ones you mention most (GitHub allows ~30 searches per minute)
        it = gh_search(f"repo:{r}", 1)
        time.sleep(2.2)
        if not it:
            continue
        it = it[0]
        days = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(it["pushed_at"].replace("Z", "+00:00"))).days
        if it.get("archived") or days > 365:
            out.append({"repo": r, "mentions": n, "archived": it.get("archived"), "days": days, "stars": it["stargazers_count"]})
        if len(out) >= top: break
    return out, len(cnt)


def topics(fs):
    c = Counter()
    for f in fs:
        t = f.read_text(errors="ignore").lower()
        for k, ws in TOPICS.items():
            c[k] += sum(t.count(w) for w in ws)
    return [k for k, v in c.most_common(5) if v >= 5]


def old_searches(days=14, top=2):
    out = []
    for name in ("reposommelier", "mcpsommelier", "skillsommelier"):
        try:
            d = json.loads((ROOT / name / "data" / "index.json").read_text())
        except Exception:
            continue
        for s in d.get("searches", []):
            try:
                age = (dt.datetime.now() - dt.datetime.strptime(s["date"], "%Y-%m-%d %H:%M")).days
            except Exception:
                continue
            best = (s.get("picks") or {}).get("best")
            if age >= days and best and len(s.get("need", "")) > 12:
                out.append({"finder": name, "need": s["need"], "age": age, "best": best})
    seen, uniq = set(), []
    for x in sorted(out, key=lambda x: -x["age"]):
        if x["need"] not in seen:
            seen.add(x["need"]); uniq.append(x)
    return uniq[:top]


def new_this_week(my_topics, top=3):
    since = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    out = []
    for t in my_topics[:3]:
        for it in gh_search(f"{TOPIC_EN[t]} created:>{since}", 8)[:8]:
            if it.get("archived") or it.get("fork") or not it.get("description") or it["stargazers_count"] < 30:
                continue
            born = dt.datetime.fromisoformat(it["created_at"].replace("Z", "+00:00"))
            per_day = it["stargazers_count"] / max(1, (dt.datetime.now(dt.timezone.utc) - born).days)
            if per_day > 300 and not it.get("license"):
                continue                       # grew too fast and has no license: often a star farm or bait
            if re.search(r"\bwindows\b", it["description"], re.I) and t != "escuela":
                continue                       # desktop apps for Windows do not run in the cloud
            if bn.NEVER.search(it["description"]) or re.search(r"leak|crack|jailbreak|pirat", it["full_name"] + it["description"], re.I):
                continue
            out.append({"topic": t, "repo": it["full_name"], "stars": it["stargazers_count"], "desc": it["description"][:140],
                        "fast": per_day > 300,
                        "license": (it.get("license") or {}).get("spdx_id") or "sin licencia", "url": it["html_url"]})
            break
        time.sleep(2.2)
    return out[:top]


def my_tools():
    tools = []
    for base in (ROOT / "Claude" / "herramientas", ROOT / "Claude" / ".claude" / "skills" / "video-claude" / "scripts"):
        for f in sorted(base.glob("*.py")) if base.exists() else []:
            doc = re.search(r'"""\s*(.+?)(?:\n|""")', f.read_text(errors="ignore"), re.S)
            if doc and not f.name.startswith("_"):
                tools.append((f.name, doc.group(1).strip().split(". ")[0][:110]))
    return tools


def combo_idea(tools, seed):
    if len(tools) < 2:
        return None
    rnd = random.Random(seed)
    a, b = rnd.sample(tools, 2)
    return {"a": a, "b": b}


def repeated_errors(top=3):
    """Errors in ../Claude/registros/errores.jsonl (herramientas/bitacora.py) that happened 2+ times: fix the root."""
    log = ROOT / "Claude" / "registros" / "errores.jsonl"
    if not log.exists():
        return []
    try:
        sys.path.insert(0, str(ROOT / "Claude" / "herramientas"))
        import bitacora
    except Exception:
        return []
    es = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
    errs = [e for e in es if e.get("tipo") == "error"]
    c = Counter(bitacora.firma(e) for e in errs)
    out = []
    for f, n in c.most_common():
        if n < 2:
            break
        group = [e for e in errs if bitacora.firma(e) == f]
        fix = group[-1].get("arreglo", "")          # the most recent case decides (an old fix may not apply to it)
        out.append({"n": n, "tool": group[-1]["herramienta"], "text": group[-1]["texto"], "fix": fix})
    return out[:top]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notes", "--notas", nargs="+", default=None)
    ap.add_argument("--top", type=int, default=0, help="only the N best recommendations (all sections mixed)")
    ap.add_argument("--no-check", action="store_true", help="no GitHub checks (fast): skips abandoned tools and new repos")
    ap.add_argument("--seed", type=int, help="change the «out of nothing» combination (default: changes every day)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    fs = files(a.notes if a.notes is not None else default_notes())
    today = dt.date.today()
    recs = []      # (priority, section, text)

    for p in pending(fs, today):
        cmd = f'python3 solutions.py "{re.sub(r"[`\"]", "", p["text"])[:90]}"'
        recs.append((60 + min(p["age"], 30), "El otro día",
                     f"El otro día ({p['date']}, hace {p['age']} días, en «{p['file']}») quedó: «{p['text'][:150]}». "
                     f"Lo podemos retomar y mejorar → `{cmd}`"))
    for e in repeated_errors():
        if e["fix"]:
            msg = (f"El error «{e['text'][:90]}» ({e['tool']}) salió {e['n']} veces. Ya hay un arreglo ({e['fix'][:80]}): "
                   f"te recomiendo aplicarlo en TODOS los lugares donde pasa, no solo en uno.")
        else:
            msg = (f"El error «{e['text'][:90]}» ({e['tool']}) salió {e['n']} veces y sigue sin arreglo de raíz → "
                   f"`python3 solutions.py \"{e['tool']}: {e['text'][:60]}\"`")
        recs.append((80 + e["n"], "Errores que se repiten", msg))
    stale, n_tools = stale_tools(fs, check=not a.no_check)
    for s in stale:
        why = "está archivado" if s["archived"] else f"no se actualiza desde hace {s['days']} días"
        recs.append((70, "Lo que usas",
                     f"Usas **{s['repo']}** (lo mencionas {s['mentions']} veces) y {why}. Te recomiendo cambiarlo antes de que falle → "
                     f"`python3 ../reposommelier/reposommelier.py --alternative \"{s['repo'].split('/')[1]}\"`"))
    rows = bn.detect(bn.text_lines([str(f) for f in fs]), "")[:3]
    for r in rows[:2]:
        name = bn.KINDS[r["kind"]]["name"]["es"]
        recs.append((40 + min(r["points"], 20), "Por si lo ocupamos",
                     f"En tus notas aparece «{name}» {r['count']} veces aunque no lo preguntaste. Por si lo ocupamos: "
                     f"{bn.KINDS[r['kind']]['fix']['es']} → `python3 bottleneck.py --notas … --run 1`"))
    for s in old_searches():
        recs.append((35, "Búsquedas viejas",
                     f"Hace {s['age']} días buscaste «{s['need'][:80]}» y lo mejor era **{s['best']}**. Puede haber algo mejor ahora → "
                     f"`python3 ../{s['finder']}/{s['finder']}.py \"{s['need'][:80]}\"`"))
    my_t = topics(fs)
    if not a.no_check and my_t:
        for n in new_this_week(my_t):
            recs.append((50, "Ideas de la nada",
                         f"Salió esta semana **[{n['repo']}]({n['url']})** ({n['stars']}★, {n['license']}{', ⚠️ creció muy rápido: revisa que no sea de estrellas infladas' if n.get('fast') else ''}) sobre «{n['topic']}», uno de tus temas: "
                         f"{n['desc']}. Idea: probarlo con lo tuyo de {n['topic']} → `python3 kit.py \"{n['desc'][:60]}\"`"))
    c = combo_idea(my_tools(), a.seed if a.seed is not None else int(today.strftime("%Y%m%d")))
    if c:
        (an, ad), (bn_, bd) = c["a"], c["b"]
        recs.append((45, "Ideas de la nada",
                     f"¿Y si juntamos dos cosas tuyas que nunca han trabajado juntas? **{an}** ({ad}) + **{bn_}** ({bd}). "
                     f"Si sale algo útil, lo volvemos un solo comando."))
    if not recs:
        recs.append((1, "Ideas de la nada", "No vi nada pendiente ni viejo; corre sin --no-check para ideas nuevas de esta semana."))
    recs.sort(key=lambda x: -x[0])
    if a.top:
        recs = recs[:a.top]
    if a.json:
        print(json.dumps([{"section": s, "text": t, "priority": p} for p, s, t in recs], ensure_ascii=False, indent=1)); return
    print(f"## 💡 Te recomiendo (aunque no preguntaste) · {today} · {len(fs)} notas leídas, {n_tools} herramientas tuyas, temas: {', '.join(my_t) or '—'}\n")
    order = ["Errores que se repiten", "El otro día", "Lo que usas", "Por si lo ocupamos", "Búsquedas viejas", "Ideas de la nada"]
    for sec in order:
        items = [t for p, s, t in recs if s == sec]
        if items:
            print(f"### {sec}")
            for t in items:
                print(f"- {t}")
            print()


if __name__ == "__main__":
    main()
