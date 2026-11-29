#!/usr/bin/env python3
"""solutions.py — several EXCELLENT ways to solve your problem (kits, repos, connectors, skills), best first.

Same file in RepoSommelier, MCPSommelier and SkillSommelier, next to kit.py and bottleneck.py.

    python3 solutions.py "YouTube bloquea las descargas desde la nube"
    python3 solutions.py "..." --no n8n "de pago"          # «no quiero n8n», «nada de pago»: out, and the next one comes in
    python3 solutions.py "..." --more                       # more options (it remembers what it already showed you)
    python3 solutions.py --bottleneck 1 --notes ~/notas     # solutions for your #1 bottleneck (bottleneck.py)

How it works
 1. PATHS: the problem is attacked from different angles, not only one search: a connector that does it, your own
    open-source repo, a skill for the agent, a combination (kit), an alternative tool, automating it, changing the
    process so the step is not needed, and building it with the pieces you already have.
 2. SEARCH + CHECK: each path searches with the three finders and keeps the best tool that WORKS (kit.py checks).
    No tool is repeated between options: each option is really a different idea.
 3. SAME LEVEL: options are ranked best → least good, but only options close to the best one pass (it does not
    lower the bar to fill the list). If you say «I don't want X», X and everything like it goes out and the next
    one at that level comes in.
 4. THERE ARE ALWAYS MORE: when the options run out, it does not say «there are no more ideas». It searches again
    with new words (synonyms, broader, narrower, other formats: MCP, CLI, API, Python), other angles and other
    sources, and always offers --more. «No more ideas» is never true.
 5. SAFE: for platform blocks only official or authorized routes; it never looks for ways to dodge a block.
Read-only: it never installs or runs what it finds.
"""
import argparse, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit                       # noqa: E402  (run_finder, normalize, choose: the same checks as the kit)
import bottleneck as bn          # noqa: E402  (bottleneck kinds and their fixing plans)

STATE = HERE / "data" / "solutions.json"
NEVER = bn.NEVER
# Never recommended, whatever the score: leaked or stolen material, cracks, jailbreaks, piracy.
UNSAFE = re.compile(r"leak|leaked|jailbreak|\bcrack|keygen|pirat|warez|stolen|dump(ed)? prompts", re.I)

# Paths (angles). Each builds queries from the problem's words. «kinds» = which finder; «hint» = words added.
PATHS = [
    {"id": "connector", "kinds": ["connector"], "hint": "", "name": {"es": "Un servicio (conector) que lo hace", "en": "A service (connector) that does it", "pt": "Um serviço (conector) que faz"}},
    {"id": "repo", "kinds": ["repo"], "hint": "open source", "name": {"es": "Tu propio repo de código abierto", "en": "Your own open-source repo", "pt": "Seu próprio repo de código aberto"}},
    {"id": "skill", "kinds": ["skill"], "hint": "", "name": {"es": "Una skill para que la IA lo haga mejor", "en": "A skill so the AI does it better", "pt": "Uma skill para a IA fazer melhor"}},
    {"id": "automate", "kinds": ["repo", "connector"], "hint": "automation workflow", "name": {"es": "Automatizarlo para que pase solo", "en": "Automate it so it happens alone", "pt": "Automatizar para acontecer sozinho"}},
    {"id": "alternative", "kinds": ["repo"], "hint": "alternative", "name": {"es": "Una herramienta alternativa", "en": "An alternative tool", "pt": "Uma ferramenta alternativa"}},
    {"id": "mcp", "kinds": ["connector", "repo"], "hint": "mcp server", "name": {"es": "Un servidor MCP para conectarlo a la IA", "en": "An MCP server to plug it into the AI", "pt": "Um servidor MCP para ligar na IA"}},
    {"id": "cli", "kinds": ["repo"], "hint": "cli tool", "name": {"es": "Una herramienta de línea de comandos", "en": "A command-line tool", "pt": "Uma ferramenta de linha de comando"}},
    {"id": "api", "kinds": ["api"], "hint": "", "name": {"es": "Una API gratis que ya lo hace", "en": "A free API that already does it", "pt": "Uma API grátis que já faz"}},
    {"id": "library", "kinds": ["repo"], "hint": "python library", "name": {"es": "Una librería para armarlo con código", "en": "A library to build it with code", "pt": "Uma biblioteca para montar com código"}},
]
SYN = {  # new words when the options run out (there are always more)
    "download": ["fetch", "get", "save"], "video": ["media", "clip"], "videos": ["media", "clips"], "transcript": ["captions", "subtitles"],
    "quota": ["rate limit", "usage limit"], "blocked": ["restricted", "access"], "block": ["access", "restriction"],
    "slow": ["fast", "speed up"], "manual": ["automatic", "automate"], "email": ["mail", "inbox"], "agents": ["assistants", "bots"],
    "notes": ["markdown", "knowledge base"], "schedule": ["cron", "trigger"], "cloud": ["server", "hosted"], "free": ["open source", "self-hosted"],
}
ES_EN = {"bajar": "download", "descargar": "download", "descargas": "downloads", "video": "video", "videos": "videos", "nube": "cloud",
         "bloquea": "blocked", "bloqueo": "block", "cuota": "quota", "límite": "limit", "correo": "email", "correos": "email",
         "transcripción": "transcript", "subtítulos": "subtitles", "lento": "slow", "tarda": "slow", "notas": "notes", "buzón": "inbox",
         "agentes": "agents", "ias": "agents", "programadas": "schedule", "a mano": "manual", "gratis": "free", "pagar": "paid",
         "imágenes": "images", "imagen": "image", "voz": "voice", "música": "music", "publicar": "publish", "tienda": "store",
         "recados": "messages", "recado": "message", "mensajes": "messages",
         "revisar": "check", "revisan": "check", "revisa": "check", "atienda": "handle", "atender": "handle", "instante": "realtime",
         "al instante": "realtime", "avisar": "notify", "avisa": "notify", "subir": "upload", "generar": "generate",
         "automatizar": "automate", "clientes": "customers", "ventas": "sales", "datos": "data", "archivos": "files",
         "traducir": "translate", "resumir": "summarize", "buscar": "search", "programar": "schedule", "despertar": "wake"}
T = {"es": {"title": "Soluciones para", "rank": "de la mejor a la menos buena · todas pasan el mismo nivel", "path": "Camino",
            "sol": "Solución", "pts": "Puntos", "why": "Por qué sirve", "how": "Cómo empezar", "idea": "💡 idea",
            "more": "Hay más caminos: corre otra vez con --more (siempre hay más ideas).",
            "no": "¿No te convence una? Pásala con --no <nombre> y entra la siguiente al mismo nivel.",
            "dropped": "Fuera por lo que no quieres", "round": "ronda", "newwords": "buscando con palabras nuevas"},
     "en": {"title": "Solutions for", "rank": "best to least good · all pass the same level", "path": "Path", "sol": "Solution",
            "pts": "Points", "why": "Why it works", "how": "How to start", "idea": "💡 idea",
            "more": "There are more paths: run again with --more (there are always more ideas).",
            "no": "Don't like one? Pass --no <name> and the next one at the same level comes in.",
            "dropped": "Out because you don't want it", "round": "round", "newwords": "searching with new words"},
     "pt": {"title": "Soluções para", "rank": "da melhor à menos boa · todas no mesmo nível", "path": "Caminho", "sol": "Solução",
            "pts": "Pontos", "why": "Por que serve", "how": "Como começar", "idea": "💡 ideia",
            "more": "Há mais caminhos: rode de novo com --more (sempre há mais ideias).",
            "no": "Não gostou de uma? Passe --no <nome> e entra a próxima no mesmo nível.",
            "dropped": "Fora pelo que você não quer", "round": "rodada", "newwords": "buscando com palavras novas"}}
IDEAS = {  # ideas that need no search: always available, so the list never ends with «no more ideas»
    "change": {"es": "Cambiar el proceso para que ese paso ya no haga falta (por ejemplo, trabajar con lo que ya tienes en vez de conseguirlo cada vez).",
               "en": "Change the process so that step is no longer needed (e.g. work with what you already have instead of getting it every time).",
               "pt": "Mudar o processo para esse passo não ser mais necessário (por exemplo, trabalhar com o que já tem em vez de buscar toda vez)."},
    "build": {"es": "Armarlo tú con piezas que ya tienes (tus conectores y scripts) en un solo comando; pídele a tu IA el script.",
              "en": "Build it yourself from pieces you already have (your connectors and scripts) as one command; ask your AI for the script.",
              "pt": "Montar você mesmo com peças que já tem (seus conectores e scripts) num só comando; peça o script à sua IA."},
    "split": {"es": "Partir el problema en pasos más chicos y buscar la mejor herramienta para cada uno (kit.py).",
              "en": "Split the problem into smaller steps and find the best tool for each one (kit.py).",
              "pt": "Dividir o problema em passos menores e achar a melhor ferramenta para cada um (kit.py)."},
    "ask": {"es": "Preguntar en la comunidad de la herramienta (issues, foros) cómo lo resuelven otros: casi siempre alguien ya lo hizo.",
            "en": "Ask the tool's community (issues, forums) how others solve it: someone almost always did it already.",
            "pt": "Perguntar na comunidade da ferramenta (issues, fóruns) como outros resolvem: quase sempre alguém já fez."},
}


def english_words(problem):
    """2-6 English search words from the problem (any language). No Gemini needed."""
    t = problem.lower()
    for es, en in sorted(ES_EN.items(), key=lambda x: -len(x[0])):
        t = re.sub(rf"\b{re.escape(es)}\b", f" {en} ", t)
    stop = set("de la el los las un una que en con por para y o mi me se lo le del al es no si ya muy más mas the a an of to in "
               "on for and or my is it this that from desde cada tengo tiene hace hacer quiero puedo".split())
    en = set(ES_EN.values()) | set(SYN) | {v for vs in SYN.values() for v in vs}
    names = {w.lower() for w in re.findall(r"\b[A-Z][A-Za-z0-9+.-]{2,}|\b\w*\d\w*\b", problem)}
    spanish = bool(re.search(r"[ñáéíóú]|\b(que|los|las|para|con|una)\b", problem.lower()))
    w = [x for x in re.findall(r"[a-z0-9][a-z0-9+.-]{2,}", t)
         if x not in stop and not NEVER.search(x) and (not spanish or x in en or x in names)]
    return list(dict.fromkeys(w))[:6]


def relevant(it, query, path_hint):
    """The option must have to do with what was searched: at least one content word of the query in its name/description."""
    hint = set(path_hint.split())
    terms = {w for w in re.findall(r"[a-z0-9]{4,}", query.lower()) if w not in hint and w not in ("official", "open", "source")}
    blob = (str(it.get("name", "")) + " " + str(it.get("desc", ""))).lower()
    return not terms or any(t[:6] in blob for t in terms)


def variants(words, round_no):
    """Round 0: the words as they are. Then: synonyms, broader (fewer words), narrower, other formats. Endless."""
    if round_no == 0 or not words:
        return words
    if round_no == 1:
        return [SYN.get(w, [w])[0] for w in words]
    if round_no == 2:
        return words[:max(2, len(words) // 2)]
    if round_no == 3:
        return [SYN.get(w, [w])[-1] for w in words][:4]
    extra = ["api", "open source", "self-hosted", "tool", "service", "plugin"][(round_no - 4) % 6]
    return words[: max(2, 5 - round_no % 3)] + [extra]


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1))


def parse_nos(problem, nos):
    """«no quiero n8n», «sin pagar», «nada de Docker», «que no sea Python», «without Docker» → exclusions."""
    found = re.findall(r"(?:no quiero|sin|nada de|que no sea|ni|without|not|no)\s+([\w.+-]+(?:\s+[\w.+-]+)?)", problem, re.I)
    out = [x.strip().lower() for x in nos + found if x.strip()]
    free = any(re.search(r"pag|paid|pago|dinero|money|\$", x) for x in out)
    kinds_out = {k for x in out for k, w in (("repo", "repo"), ("connector", "conector"), ("connector", "connector"), ("skill", "skill"))
                 if re.search(rf"\b{w}s?\b", x)}
    return [x for x in out if not re.search(r"pag|paid|pago|dinero|money|\$", x)], free, kinds_out


def excluded(it, nos):
    blob = " ".join(str(it.get(k) or "") for k in ("name", "desc", "repo", "url")).lower()
    if UNSAFE.search(blob):
        return "seguridad: material filtrado o pirata"
    return next((n for n in nos if n and n in blob), None)


def search_path(path, words, where, free, inventory, minimum):
    """Best verified tool for one path. Returns list of options (one per kind found)."""
    q = " ".join(words + ([path["hint"]] if path["hint"] else [])).strip()
    q = " ".join(NEVER.sub("", q).split())
    found = []
    for kind in path["kinds"]:
        out = kit.run_finder(kind, q, where, free, inventory, top=6)
        if not isinstance(out, dict) or out.get("missing") or out.get("error"):
            continue
        good, paid, _ = kit.choose(kind, kit.normalize(kind, out), free, True, minimum)
        for it in good:
            if not relevant(it, q, path["hint"]):
                continue
            it["kind"], it["path"], it["query"] = kind, path["id"], q
            found.append(it)
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem", nargs="?", default="", help="your problem, in any language")
    ap.add_argument("--no", "--sin", dest="nos", nargs="+", default=[], help="what you do NOT want (names or words): n8n, docker, de pago…")
    ap.add_argument("--more", "--mas", action="store_true", help="more options; it skips what it already showed you")
    ap.add_argument("--count", type=int, default=5, help="how many options (default 5)")
    ap.add_argument("--gap", type=int, default=20, help="same level = at most this many points below the best (default 20)")
    ap.add_argument("--min", type=int, default=50)
    ap.add_argument("--rounds", type=int, default=4, help="new-word rounds when options run out (default 4; there are always more)")
    ap.add_argument("--bottleneck", type=int, metavar="N", help="solve your bottleneck #N (bottleneck.py) instead of a typed problem")
    ap.add_argument("--notes", "--notas", nargs="+", default=[])
    ap.add_argument("--where", default="cloud")
    ap.add_argument("--inventory", default=os.environ.get("SOMMELIER_INVENTORY"))
    ap.add_argument("--lang")
    ap.add_argument("--reset", action="store_true", help="forget what was shown for this problem")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--save", "--guardar", dest="save", metavar="FILE",
                    help="phase 1: search, check and SAVE all candidates + print a review sheet for your AI agent, then stop")
    ap.add_argument("--from", "--desde", dest="load", metavar="FILE", help="phase 2: use the candidates saved with --save")
    ap.add_argument("--review", "--revision", dest="review", metavar="FILE|JSON",
                    help='phase 2: the review written by your AI agent: {"order": ["name", ...], "drop": ["name"], '
                         '"why": {"name": "why it fits"}, "add": [{"name", "path", "why", "how", "url"}]}')
    a = ap.parse_args()
    if a.load:
        return review_phase(a)

    focus_kind = None
    if a.bottleneck:
        rows = bn.detect(bn.text_lines(a.notes) + bn.finder_history(), a.problem)
        if len(rows) < a.bottleneck:
            sys.exit("No hay tantos cuellos de botella: corre bottleneck.py primero.")
        r = rows[a.bottleneck - 1]
        focus_kind = r["kind"]
        mine = [l for s, l in r["evidence"] if s == "tú"]
        a.problem = (mine[0] if mine else r["evidence"][0][1])[:200]
    if not a.problem:
        ap.error("describe your problem, or pass --bottleneck N")
    lang = (a.lang or bn.guess_lang(a.problem))[:2]
    L = T.get(lang, T["es"])
    nos, want_free, kinds_out = parse_nos(a.problem, a.nos)
    free = want_free or bool(re.search(r"\bgratis\b|\bfree\b|grátis|sin pagar", a.problem, re.I))
    key = re.sub(r"\W+", " ", a.problem.lower()).strip()[:120]
    st = load_state()
    mem = st.setdefault(key, {"shown": [], "rejected": [], "round": 0})
    if a.reset:
        mem.update(shown=[], rejected=[], round=0)
    mem["rejected"] = list(dict.fromkeys(mem["rejected"] + nos))
    nos = mem["rejected"]
    skip = set(mem["shown"]) if a.more else set()

    words = english_words(re.sub(r"(?:no quiero|nada de|que no sea|without)\s+[\w.+-]+", " ", a.problem, flags=re.I))
    if focus_kind or not words:
        rows = bn.detect([], a.problem)
        focus_kind = focus_kind or (rows[0]["kind"] if rows else None)
    kinds_found = [r["kind"] for r in bn.detect([], a.problem)]
    if focus_kind and focus_kind not in kinds_found: kinds_found.insert(0, focus_kind)
    seeds = [s["query"] for k in kinds_found[:2] for s in bn.KINDS[k]["steps"]]
    if len(words) < 3 and seeds:      # few useful words: the plan of the bottleneck gives the base words
        words = list(dict.fromkeys(words + seeds[0].split()))[:6]
    block = focus_kind == "platform_block" or bool(re.search(r"bloque|blocked|403|captcha|bot", a.problem, re.I))

    paths = [p for p in PATHS if not (set(p["kinds"]) <= kinds_out)]
    if block:      # blocked platform: only official/authorized routes, never «alternative» tools that scrape around it
        paths = [p for p in paths if p["id"] in ("connector", "skill", "mcp", "library", "api")]
        words = words + ["official"]
    pool, used, dropped, rnd = [], set(), [], mem["round"] if a.more else 0
    start = rnd
    while True:
        wv = variants(words, rnd)
        jobs = [(p, wv) for p in paths]
        if rnd == 0 and seeds:   # also the plan that fixes this kind of bottleneck
            jobs += [({"id": f"fix{i}", "kinds": ["repo", "skill"], "hint": "", "name": {"es": "Lo que arregla este tipo de cuello",
                       "en": "What fixes this kind of bottleneck", "pt": "O que resolve esse tipo de gargalo"}}, s.split()) for i, s in enumerate(seeds[:3])]
        print(f"· {L['round']} {rnd + 1}{' — ' + L['newwords'] if rnd > start else ''}: {' '.join(wv)}", file=sys.stderr, flush=True)
        with ThreadPoolExecutor(max_workers=4) as ex:
            res = list(ex.map(lambda j: (j[0], search_path(j[0], j[1], a.where, free, a.inventory, a.min)), jobs))
        for p, items in res:
            for it in items:
                nm = it["name"]
                if nm in used or nm in skip:
                    continue
                why = excluded(it, nos)
                if why:
                    dropped.append((nm, why)); used.add(nm); continue
                if it["kind"] in kinds_out:
                    continue
                used.add(nm)
                pool.append(dict(it, path_name=next((x["name"] for x in PATHS + [p] if x["id"] == it["path"]), p["name"])))
        pool.sort(key=lambda x: (x.get("verified") is None, -x["score"]))
        top = pool[0]["score"] if pool else 0
        level = [x for x in pool if x["score"] >= max(a.min, top - a.gap)]
        # one option per path first (different ideas), then the rest of the same level
        picked, seen_paths = [], set()
        fam = lambda x: re.sub(r"\d+$", "", x["path"])          # fix0/fix1/fix2 are the same path
        for x in level:                                         # 1st: the best of each different path (different ideas)
            if fam(x) not in seen_paths:
                picked.append(x); seen_paths.add(fam(x))
        picked = picked[:a.count]
        picked += [x for x in level if x not in picked]          # then the rest of the same level
        picked = sorted(picked[:a.count], key=lambda x: -x["score"]) + picked[a.count:]
        rnd += 1
        if len(picked) >= a.count or rnd - start >= a.rounds:
            break
    if a.save:      # phase 1: keep EVERYTHING that passed the checks (not only the same level) for the agent to review
        Path(a.save).write_text(json.dumps({"problem": a.problem, "lang": lang, "excluded": nos, "free": free,
                                            "candidates": [{k: v for k, v in x.items() if k != "path_name"} | {"path_label": x["path_name"][lang]}
                                                           for x in pool]}, ensure_ascii=False, indent=1))
        print(f"# REVIEW SHEET — {a.problem}\nFor each candidate decide: does it REALLY solve this problem? Order the good ones best → "
              f"least good (all must be excellent), drop the rest, and ADD your own ideas if better ones exist (there always are).\n")
        for x in pool:
            print(f"- «{x['name']}» ({x['kind']}, {x['path_name'][lang]}, {x['score']} pts{', paid' if x.get('paid') else ''}) — {(x.get('desc') or '')[:150]}")
        print(f'\nThen: solutions.py --from {a.save} --review \'{{"order": ["name", ...], "drop": ["name"], "why": {{"name": "..."}}, '
              f'"add": [{{"name": "...", "path": "...", "why": "...", "how": "...", "url": "..."}}]}}\'')
        return
    picked = picked[:a.count]
    ideas = [] if len(picked) >= a.count else [k for k in IDEAS][: a.count - len(picked)]
    mem["shown"] = list(dict.fromkeys(mem["shown"] + [x["name"] for x in picked]))
    mem["round"] = rnd
    save_state(st)

    if a.json:
        print(json.dumps({"problem": a.problem, "excluded": nos, "free": free,
                          "options": [{"rank": i, "path": x["path_name"][lang], "kind": x["kind"], "name": x["name"], "url": x.get("url"),
                                       "score": x["score"], "verified": x.get("verified"), "why": x.get("desc", "")[:200],
                                       "how": x.get("how")} for i, x in enumerate(picked, 1)],
                          "ideas": [IDEAS[k][lang] for k in ideas], "more": "--more"}, ensure_ascii=False, indent=1))
        return
    print(f"# {L['title']}: {a.problem}\n_{L['rank']}_\n")
    print(f"| # | {L['path']} | {L['sol']} | {L['pts']} | {L['why']} | {L['how']} |")
    print("|---|---|---|---|---|---|")
    icon = {"repo": "📦", "connector": "🔌", "skill": "🎓", "api": "🌐"}
    for i, x in enumerate(picked, 1):
        ok = " ✔" if x.get("verified") else " ⚠️" if x.get("verified") is None else ""
        flags = (" ✅ ya lo tienes" if x.get("have") else "") + (" 💳" if x.get("paid") else "") + \
                (" ⚠️ licencia" if x.get("license_flag") == "check" else " ⛔ no comercial" if x.get("license_flag") == "nc" else "")
        name = f"[{x['name']}]({x['url']})" if x.get("url") else x["name"]
        print(f"| {i} | {x['path_name'][lang]} | {icon.get(x['kind'], '')} {name}{ok}{flags} | {x['score']} | "
              f"{(x.get('desc') or '').replace('|', '/')[:110]} | `{(x.get('how') or '')[:70]}` |")
    for j, k in enumerate(ideas, len(picked) + 1):
        print(f"| {j} | {L['idea']} | — | — | {IDEAS[k][lang]} | — |")
    if dropped:
        print(f"\n**{L['dropped']}:** " + ", ".join(f"{n} («{w}»)" for n, w in dropped[:10]))
    print(f"\n{L['no']}\n{L['more']}")


def review_phase(a):
    """Phase 2: the agent's review decides. Kept order = the agent's; added ideas are marked 🧠."""
    st = json.loads(Path(a.load).read_text())
    lang = st.get("lang", "es")
    L = T.get(lang, T["es"])
    rv = json.loads(a.review if (a.review or "").lstrip().startswith("{") else Path(a.review).read_text()) if a.review else {}
    by = {c["name"]: c for c in st["candidates"]}
    drop = set(rv.get("drop", []))
    order = [n for n in rv.get("order", []) if n in by and n not in drop]
    rest = [] if rv.get("order") else [c["name"] for c in sorted(st["candidates"], key=lambda c: -c["score"]) if c["name"] not in drop]
    rows = [dict(by[n], why_review=(rv.get("why") or {}).get(n)) for n in order + rest]
    added = rv.get("add", [])
    icon = {"repo": "📦", "connector": "🔌", "skill": "🎓", "api": "🌐"}
    print(f"# {L['title']}: {st['problem']}\n_{L['rank']} · 🔎 = encontrado y verificado · 🧠 = idea agregada en la revisión_\n")
    print(f"| # | {L['path']} | {L['sol']} | {L['why']} | {L['how']} |")
    print("|---|---|---|---|---|")
    i = 0
    for x in rows:
        i += 1
        name = f"[{x['name']}]({x['url']})" if x.get("url") else x["name"]
        print(f"| {i} | {x.get('path_label', '')} | 🔎 {icon.get(x.get('kind'), '')} {name}{' 💳' if x.get('paid') else ''} | "
              f"{(x.get('why_review') or x.get('desc') or '').replace('|', '/')[:140]} | `{(x.get('how') or '')[:70]}` |")
    for x in added:
        i += 1
        name = f"[{x['name']}]({x['url']})" if x.get("url") else x["name"]
        print(f"| {i} | {x.get('path', '')} | 🧠 {name} | {(x.get('why') or '').replace('|', '/')[:140]} | `{(x.get('how') or '')[:70]}` |")
    if drop:
        print(f"\n**{L['dropped']}:** " + ", ".join(sorted(drop)))
    print(f"\n{L['no']}\n{L['more']}")


if __name__ == "__main__":
    main()
