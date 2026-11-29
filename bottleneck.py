#!/usr/bin/env python3
"""bottleneck.py — finds YOUR bottleneck (what slows you down or blocks you) and the kit that fixes it.

Same file in RepoSommelier, MCPSommelier and SkillSommelier. It sits next to kit.py and uses it.

    python3 bottleneck.py "cada video lo bajo a mano, Gemini me da 429 y YouTube bloquea la nube"
    python3 bottleneck.py --notes ~/notas ~/proyecto/docs            # read your notes/logs and find it alone
    python3 bottleneck.py --notes docs --run 2 --no-gemini            # also build the kit for the top 2
    python3 bottleneck.py "..." --json                                # for agents

How it works
 1. EVIDENCE: what you say + your notes, logs and docs (.md .txt .log) + the history of the three finders
    (searches whose repos were blocked, verdicts «bad», blockers of your place profile).
 2. DETECT: each line is checked against 10 kinds of bottleneck (quota, platform block, manual work, waiting,
    hardware, logins, always-on, coordination, quality, cost) in Spanish, English and Portuguese.
 3. RANK: points = how often it shows up × how much that kind of bottleneck costs you. Repeated lines count once.
 4. FIX: each bottleneck has a plan of steps (what kind of repo, connector or skill fixes it) that is passed to
    kit.py, which searches the whole web, checks that each thing works and gives the best combination.
 5. SAFE: for platform blocks it only looks for official or authorized routes (official APIs, data providers,
    your own files). It never searches for ways to dodge a block (proxies, captcha solvers, stealth, cookies).
Read-only: it never installs or runs what it finds.
"""
import argparse, json, os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = HERE / "kit.py"
TEXT_EXT = {".md", ".txt", ".log", ".jsonl", ".json", ".csv"}
NEVER = re.compile(r"bypass|captcha|stealth|undetect|proxy rotat|residential prox|cookie|evade|evasion|spoof|anti[- ]?bot", re.I)

# Each kind: words that reveal it (es/en/pt), weight (how much it hurts), what fixes it, and the plan for kit.py.
KINDS = {
    "quota": {
        "name": {"es": "Cuotas y límites de API", "en": "API quotas and limits", "pt": "Cotas e limites de API"},
        "re": r"\b429\b|quota|cuota|cota|rate.?limit|l[ií]mite (diario|semanal|de uso)|sin cr[eé]ditos|out of credits|"
              r"resource.?exhausted|se (me )?acab[oó] (la cuota|los cr[eé]ditos)|too many requests",
        "w": 3,
        "fix": {"es": "Cadena de respaldo entre proveedores gratis, caché de respuestas y control del presupuesto.",
                "en": "Fallback chain between free providers, response cache and budget tracking.",
                "pt": "Cadeia de reserva entre provedores grátis, cache de respostas e controle de orçamento."},
        "steps": [{"step": "Fallback between AI providers when one hits its quota", "query": "llm gateway fallback router free tier providers", "kinds": ["repo", "connector"]},
                  {"step": "Cache API answers to spend less quota", "query": "cache llm api responses", "kinds": ["repo"]},
                  {"step": "Track credits and quota budget", "query": "api usage budget tracking quota", "kinds": ["repo", "skill"]}]},
    "platform_block": {
        "name": {"es": "Bloqueos de plataforma", "en": "Platform blocks", "pt": "Bloqueios de plataforma"},
        "re": r"bloque[ao]|blocked|\b403\b|bot.?check|sign in to confirm|not a bot|captcha|forbidden|"
              r"ip (bloqueada|blocked)|bloqueia",
        "w": 3,
        "fix": {"es": "Rutas oficiales o autorizadas: APIs oficiales, proveedores de datos y tus propios archivos. Nunca saltarse el bloqueo.",
                "en": "Official or authorized routes: official APIs, data providers and your own files. Never dodge the block.",
                "pt": "Rotas oficiais ou autorizadas: APIs oficiais, provedores de dados e seus próprios arquivos. Nunca contornar o bloqueio."},
        "steps": [{"step": "Official API or authorized data provider for that platform", "query": "official api data provider transcript metadata", "kinds": ["connector"]},
                  {"step": "Work from your own files instead of downloading", "query": "upload your own media files analyze", "kinds": ["repo", "skill"]}]},
    "manual": {
        "name": {"es": "Trabajo manual repetido", "en": "Repeated manual work", "pt": "Trabalho manual repetido"},
        "re": r"a mano|manualmente|\bmanual\b|copiar y pegar|copy.?paste|cada vez|por cada|otra vez|de nuevo|"
              r"una por una|uno por uno|every time|by hand|toda vez|à mão|repetir|repetitivo|repetitive",
        "w": 2,
        "fix": {"es": "Automatizarlo: un flujo (n8n o script) que lo haga solo, o una skill que lo vuelva un comando.",
                "en": "Automate it: a workflow (n8n or a script) that does it alone, or a skill that turns it into one command.",
                "pt": "Automatizar: um fluxo (n8n ou script) que faça sozinho, ou uma skill que vire um comando."},
        "steps": [{"step": "Workflow automation that runs the repeated steps", "query": "workflow automation self-hosted", "kinds": ["repo", "connector"]},
                  {"step": "Turn the repeated task into one agent command", "query": "automate repetitive task agent skill", "kinds": ["skill"]}]},
    "waiting": {
        "name": {"es": "Esperas y lentitud", "en": "Waiting and slowness", "pt": "Esperas e lentidão"},
        "re": r"tarda|tard[oó]|lento|lenta|esperar|esperando|espera de|timeout|tiempo de espera|slow|takes (too )?long|"
              r"demora|horas en|minutos en|cold start",
        "w": 2,
        "fix": {"es": "Trabajo en paralelo, colas en segundo plano, caché y arranque en caliente.",
                "en": "Parallel work, background queues, caching and warm starts.",
                "pt": "Trabalho em paralelo, filas em segundo plano, cache e partida a quente."},
        "steps": [{"step": "Run jobs in parallel / in a background queue", "query": "background job queue parallel workers", "kinds": ["repo"]},
                  {"step": "Speed up the slow step", "query": "speed up processing cache", "kinds": ["repo", "skill"]}]},
    "hardware": {
        "name": {"es": "Disco, memoria o GPU", "en": "Disk, memory or GPU", "pt": "Disco, memória ou GPU"},
        "re": r"no space left|sin espacio|disco lleno|disk full|espacio libre|out of memory|\bOOM\b|memoria|sin gpu|no gpu|"
              r"\bcuda\b|vram|se llen[oó] el disco|falta(n)? (de )?(disco|espacio)",
        "w": 2,
        "fix": {"es": "Modelos ligeros que corren en CPU, GPU por segundo solo cuando haga falta y limpieza automática.",
                "en": "Light CPU models, per-second GPU only when needed and automatic cleanup.",
                "pt": "Modelos leves em CPU, GPU por segundo só quando precisar e limpeza automática."},
        "steps": [{"step": "Lighter model that runs on CPU", "query": "lightweight cpu inference onnx quantized", "kinds": ["repo"]},
                  {"step": "Rent GPU by the second only when needed", "query": "serverless gpu per second", "kinds": ["connector", "repo"]}]},
    "access": {
        "name": {"es": "Inicios de sesión y llaves", "en": "Logins and keys", "pt": "Logins e chaves"},
        "re": r"iniciar sesi[oó]n|inicio de sesi[oó]n|\blogin\b|oauth|api key|clave api|llave|token|navegador local|"
              r"no browser|sin navegador|reconectar|volver a conectar|expir[oó]|expired",
        "w": 2,
        "fix": {"es": "Llaves guardadas de forma segura, inicio de sesión por código de dispositivo y conectores que renuevan solos.",
                "en": "Safely stored keys, device-code login and connectors that renew by themselves.",
                "pt": "Chaves guardadas com segurança, login por código de dispositivo e conectores que renovam sozinhos."},
        "steps": [{"step": "Store and inject secrets safely", "query": "secrets manager self-hosted", "kinds": ["repo"]},
                  {"step": "Login without a local browser", "query": "oauth device code flow cli", "kinds": ["repo", "skill"]}]},
    "always_on": {
        "name": {"es": "No está encendido 24/7", "en": "Not always on", "pt": "Não fica ligado 24/7"},
        "re": r"se duerme|dormid|apagad|encendid|24/7|siempre (despierto|encendido)|tareas programadas|programad|"
              r"\bcron\b|despierta|wake|sleeps|spins down|se borra al terminar|ef[ií]mer",
        "w": 2,
        "fix": {"es": "Un servidor siempre encendido (VPS gratis o barato) y avisos por evento (webhooks) en vez de horarios.",
                "en": "An always-on server (free or cheap VPS) and event triggers (webhooks) instead of schedules.",
                "pt": "Um servidor sempre ligado (VPS grátis ou barato) e gatilhos por evento (webhooks) em vez de horários."},
        "steps": [{"step": "Always-on self-hosted automation server", "query": "self-hosted automation server webhook", "kinds": ["repo", "connector"]},
                  {"step": "React to events instead of schedules", "query": "webhook event trigger agent", "kinds": ["repo", "skill"]}]},
    "coordination": {
        "name": {"es": "Coordinación entre IAs o personas", "en": "Coordination between AIs or people", "pt": "Coordenação entre IAs ou pessoas"},
        "re": r"recado|turno|esperando a|coordinar|coordinaci[oó]n|handoff|entre ias|entre las ias|le toca a|"
              r"avisarle|pasarle|between agents|multi.?agent",
        "w": 1,
        "fix": {"es": "Un buzón o bus de mensajes con estados y avisos, y reglas claras de quién hace qué.",
                "en": "A mailbox or message bus with states and alerts, and clear rules of who does what.",
                "pt": "Uma caixa ou barramento de mensagens com estados e avisos, e regras claras de quem faz o quê."},
        "steps": [{"step": "Message bus / task board between agents", "query": "multi-agent message bus task board", "kinds": ["repo"]},
                  {"step": "Orchestrate a team of agents", "query": "agent team orchestration", "kinds": ["skill"]}]},
    "quality": {
        "name": {"es": "Errores y resultados malos", "en": "Errors and bad results", "pt": "Erros e resultados ruins"},
        "re": r"invent[oó]|alucin|halluc|mal puest|incorrect|equivoc|no coincide|wrong|inaccurate|err[oó]neo|"
              r"se equivoca|resultado malo|sali[oó] mal|falso positivo",
        "w": 2,
        "fix": {"es": "Verificar con una segunda fuente (comparar, corregir) y pruebas automáticas del resultado.",
                "en": "Check against a second source (compare, correct) and automatic tests of the result.",
                "pt": "Verificar com uma segunda fonte (comparar, corrigir) e testes automáticos do resultado."},
        "steps": [{"step": "Verify AI output against a second source", "query": "llm output verification evaluation", "kinds": ["repo", "skill"]}]},
    "cost": {
        "name": {"es": "Costo o licencias", "en": "Cost or licenses", "pt": "Custo ou licenças"},
        "re": r"de pago|cuesta|caro|pagar|suscripci[oó]n|\$\d|usd|no comercial|non.?commercial|cc.?by.?nc|paid|pricing|"
              r"precio|pago mensual",
        "w": 1,
        "fix": {"es": "Alternativas gratis y de código abierto con licencia que permita ganar dinero.",
                "en": "Free open-source alternatives with a license that allows making money.",
                "pt": "Alternativas grátis e de código aberto com licença que permita ganhar dinheiro."},
        "steps": [{"step": "Free open-source alternative with commercial license", "query": "open source free alternative self-hosted", "kinds": ["repo"]}]},
}
# A line of your notes only counts if it also says something went wrong (a note that just DESCRIBES prices or
# a slow camera move is not your bottleneck). What you say yourself always counts.
PAIN = re.compile(r"no (se )?(puede|pudo|pude|funciona|funcion[oó]|sirve|deja|alcanza|carga)|fall[aóo]|fail|error|"
                  r"bloque|block|⚠️|❌|🚫|pendiente|pending|problema|problem|se acab|tuve que|tengo que|hay que|"
                  r"otra vez|de nuevo|cada vez|\b429\b|\b403\b|\b404\b|timeout|se tard[oó] (mucho|horas)|sin (cuota|cr[eé]ditos|espacio|gpu|acceso)|"
                  r"no hay|falta|missing|broken|roto|se borr|perd[ií]|blocked|denied|denegad|rechaz|cuello de botella|bottleneck", re.I)
T = {"es": {"title": "Tus cuellos de botella", "pts": "Puntos", "ev": "Evidencia", "fix": "Qué lo arregla",
            "none": "No encontré cuellos de botella claros. Describe tu flujo con más detalle o pasa --notes.",
            "kit": "Kit para arreglarlo", "cmd": "Para buscar el kit", "src": "fuentes leídas", "lines": "líneas"},
     "en": {"title": "Your bottlenecks", "pts": "Points", "ev": "Evidence", "fix": "What fixes it",
            "none": "No clear bottleneck found. Describe your workflow in more detail or pass --notes.",
            "kit": "Kit to fix it", "cmd": "To search the kit", "src": "sources read", "lines": "lines"},
     "pt": {"title": "Seus gargalos", "pts": "Pontos", "ev": "Evidência", "fix": "O que resolve",
            "none": "Não achei gargalos claros. Descreva seu fluxo com mais detalhe ou passe --notes.",
            "kit": "Kit para resolver", "cmd": "Para buscar o kit", "src": "fontes lidas", "lines": "linhas"}}


def guess_lang(t):
    t = " " + t.lower() + " "
    # Portuguese only with letters/words Spanish never uses («está», «para», «que» are both languages)
    if re.search(r"[ãõç]|\b(você|não|então|também|isso|muito|está bem|obrigad)\b", t): return "pt"
    if re.search(r"[ñ¿¡áéíóú]|\b(que|cada|para|pero|tengo|quiero|una|los|las|por|desde|hace|mis?|del)\b", t): return "es"
    return "en"


def text_lines(paths, max_files=400):
    """(source, line) of every text file under the given paths."""
    out, n = [], 0
    for p in paths:
        p = Path(p).expanduser()
        files = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXT
                                                and "node_modules" not in f.parts and ".git" not in f.parts)
        for f in files:
            if n >= max_files: break
            n += 1
            try:
                for i, ln in enumerate(f.read_text(errors="ignore").splitlines(), 1):
                    if 8 <= len(ln.strip()) <= 600:
                        out.append((f"{f.name}:{i}", ln.strip()))
            except Exception:
                pass
    return out


def finder_history():
    """Lines from the three finders' own history: blocked searches, bad verdicts, place blockers."""
    out = []
    for name in ("reposommelier", "mcpsommelier", "skillsommelier"):
        for idx in (ROOT / name / "data" / "index.json",):
            try:
                d = json.loads(idx.read_text())
            except Exception:
                continue
            for repo, v in (d.get("verdicts") or {}).items():
                if v.get("verdict") == "bad":
                    out.append((f"{name}:veredicto", f"{repo} salió mal: {v.get('note', '')}"))
            for s in (d.get("searches") or [])[-30:]:
                for b in s.get("blocked", []) or []:
                    out.append((f"{name}:búsqueda", f"bloqueado: {b}"))
        for prof in (ROOT / name / "profiles").glob("*.json") if (ROOT / name / "profiles").exists() else []:
            try:
                for b in json.loads(prof.read_text()).get("blockers", []):
                    out.append((f"{name}:perfil {prof.stem}", f"bloqueado en {prof.stem}: {b}"))
            except Exception:
                pass
    return out


def detect(lines, user_text):
    hits = defaultdict(list)
    seen = set()
    all_lines = [("tú", s.strip()) for s in re.split(r"(?<=[.!?;\n])\s+|,\s+|\s+y\s+(?=(?:la|las|el|los|cada|me|mi|no|se)\b)", user_text or "") if len(s.strip()) > 6]
    all_lines += lines
    for src, ln in all_lines:
        key = re.sub(r"\W+", " ", ln.lower())[:120]
        if key in seen: continue
        if src != "tú" and ":" in src and not src.split(":")[1].startswith(("veredicto", "búsqueda", "perfil")) and not PAIN.search(ln):
            continue
        seen.add(key)
        for k, d in KINDS.items():
            if re.search(d["re"], ln, re.I):
                hits[k].append((src, ln))
    rows = []
    for k, ev in hits.items():
        mine = sum(1 for s, _ in ev if s == "tú")            # what you say weighs most: you feel it every day
        pts = (len(ev) - mine + 5 * mine) * KINDS[k]["w"]
        rows.append({"kind": k, "points": pts, "count": len(ev), "evidence": ev})
    return sorted(rows, key=lambda r: -r["points"])


def plan_for(kind, lang, extra=""):
    steps = []
    for s in KINDS[kind]["steps"]:
        q = (s["query"] + (" " + extra if extra else "")).strip()
        q = NEVER.sub("", q)                                   # never search for ways around a block
        steps.append({"step": s["step"], "query": " ".join(q.split()), "kinds": s["kinds"], "why": KINDS[kind]["fix"]["en"]})
    return {"lang": lang, "free": True, "commercial": True, "steps": steps}


def topic_words(ev, n=3, user_only=True):
    """A few concrete words of the evidence (tool names) to aim the kit search, e.g. «gemini», «youtube»."""
    stop = set("que con para por los las una uno del sin pero como cuando este esta esto todo cada ver hay muy más mas "
               "the and for with from that this you your not are was have has its".split())
    cnt = defaultdict(int)
    mine = [x for x in ev if x[0] == "tú"]
    for _, ln in (mine if (user_only and mine) else ev):
        for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{3,}", ln):
            wl = w.lower()
            if wl in stop or NEVER.search(wl): continue
            if w[0].isupper() or re.search(r"\d", w): cnt[wl] += 1
    need = 1 if (user_only and mine) else 3
    return [w for w, c in sorted(cnt.items(), key=lambda x: -x[1]) if c >= need][:n]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("describe", nargs="?", default="", help="describe your workflow and what bothers you, any language")
    ap.add_argument("--notes", "--notas", nargs="+", default=[], help="folders or files with your notes, logs and docs")
    ap.add_argument("--no-history", action="store_true", help="do not read the finders' history and profiles")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--run", type=int, default=0, metavar="N", help="also build the kit (kit.py) for the top N bottlenecks")
    ap.add_argument("--where", default="cloud")
    ap.add_argument("--no-gemini", action="store_true")
    ap.add_argument("--inventory", default=os.environ.get("SOMMELIER_INVENTORY"))
    ap.add_argument("--lang")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.describe and not a.notes and a.no_history:
        ap.error("describe your workflow, or pass --notes")
    lang = (a.lang or guess_lang(a.describe or "que") )[:2]
    L = T.get(lang, T["es"])
    lines = text_lines(a.notes) + ([] if a.no_history else finder_history())
    rows = detect(lines, a.describe)[:a.top]
    for r in rows:
        r["focus"] = topic_words(r["evidence"])
        r["plan"] = plan_for(r["kind"], lang, " ".join(r["focus"][:1]))
    if a.json:
        print(json.dumps([{"bottleneck": KINDS[r["kind"]]["name"][lang], "kind": r["kind"], "points": r["points"],
                           "count": r["count"], "focus": r["focus"], "fix": KINDS[r["kind"]]["fix"][lang],
                           "evidence": [f"{s}: {l[:160]}" for s, l in r["evidence"][:5]], "plan": r["plan"]} for r in rows],
                         ensure_ascii=False, indent=1))
        if not a.run: return
    else:
        print(f"# {L['title']}  ·  {len(set(s.split(':')[0] for s, _ in lines))} {L['src']}, {len(lines)} {L['lines']}\n")
        if not rows:
            print(L["none"]); return
        print(f"| # | {L['title'][4:].strip().capitalize() if lang == 'es' else 'Bottleneck'} | {L['pts']} | {L['ev']} | {L['fix']} |")
        print("|---|---|---|---|---|")
        for i, r in enumerate(rows, 1):
            ev = " · ".join(f"«{l[:70]}» ({s})" for s, l in r["evidence"][:2])
            print(f"| {i} | {KINDS[r['kind']]['name'][lang]} | {r['points']} ({r['count']}×) | {ev} | {KINDS[r['kind']]['fix'][lang]} |")
        print(f"\n## {L['cmd']}")
        for i, r in enumerate(rows, 1):
            goal = KINDS[r["kind"]]["fix"][lang]
            print(f"{i}. {KINDS[r['kind']]['name'][lang]}:\n   python3 kit.py \"{goal}\" --plan '{json.dumps(r['plan'], ensure_ascii=False)}' --where {a.where}")
    for r in rows[:a.run]:
        goal = KINDS[r["kind"]]["fix"][lang]
        print(f"\n{'=' * 70}\n🧰 {L['kit']}: {KINDS[r['kind']]['name'][lang]}\n{'=' * 70}", flush=True)
        cmd = [sys.executable, str(KIT), goal, "--plan", json.dumps(r["plan"]), "--where", a.where, "--lang", lang]
        if a.no_gemini: cmd.append("--no-gemini")
        if a.inventory: cmd += ["--inventory", a.inventory]
        subprocess.run(cmd)


if __name__ == "__main__":
    main()
