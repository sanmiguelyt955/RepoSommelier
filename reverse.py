#!/usr/bin/env python3
"""reverse.py — CLEAN reverse engineering: understand what something does and how, then build OUR OWN version.

Same file in RepoSommelier, MCPSommelier and SkillSommelier. Works with repos, skills, web pages and apps by name.

    python3 reverse.py https://github.com/zhouxiaoka/autoclip              # a repo
    python3 reverse.py obra/superpowers/brainstorming                       # a skill (owner/repo/skill)
    python3 reverse.py https://www.opus.pro                                 # a public web page (Firecrawl)
    python3 reverse.py "Opus Clip"                                          # just a name: it finds the page/repo
    python3 reverse.py <target> --out ../Claude/docs/reversa                # where the sheet (ficha) is saved
    python3 reverse.py https://original.com --compare https://nuestra.app   # + screenshots side by side and % difference

What it does
 1. LOOK (public material only): README + license + stars of a repo, SKILL.md of a skill, the text of a public page.
 2. LEARN HOW TO BUILD IT: matching tutorials from codecrafters-io/build-your-own-x («build your own X»).
 3. SHORTCUTS: free APIs that already do part of it (public-apis, via apis.py).
 4. FICHA (sheet), written with the AI fallback (Gemini → Workers AI): what it does, inputs/outputs, how it works,
    what makes it good, HOW WE WOULD BUILD OURS with the tools we already have, and limits (license, no copying).
Rules: it never copies closed code, assets or brands, never logs in, never goes around paywalls or blocks. Open-source
code may be read, but its license still applies: the sheet says it, and «our version» is always written from scratch.
"""
import argparse, json, os, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "Claude" / "herramientas"))
BYOX = "https://raw.githubusercontent.com/codecrafters-io/build-your-own-x/master/README.md"
OUR_TOOLS = ("Cloudflare Workers + R2 (servidor siempre encendido, gratis), Obsidian 2.0 (notas + buzón + guardián + vigía), "
             "Workers AI y Gemini con respaldo (ia_respaldo.py), Python/ffmpeg/Playwright/Chromium en la nube de Claude, "
             "Remotion y Kubo Studio (Blender) para video, vidIQ + YTAPI + Firecrawl para ver videos y web, "
             "los buscadores RepoSommelier/MCPSommelier/SkillSommelier/apis.py, REA para analizar apps y páginas públicas")


def get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 reverse.py"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def firecrawl(url):
    """Public page → markdown (Firecrawl; in Claude's cloud the proxy adds the key)."""
    key = os.environ.get("FIRECRAWL_API_KEY", "proxy-injected")
    body = json.dumps({"url": url, "formats": ["markdown"], "onlyMainContent": True}).encode()
    req = urllib.request.Request("https://api.firecrawl.dev/v2/scrape", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        d = json.loads(r.read())
    return (d.get("data") or {}).get("markdown", "")


def gh_meta(full):
    import subprocess
    r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f"q=repo:{full}"], capture_output=True, text=True, timeout=60)
    try:
        it = json.loads(r.stdout)["items"][0]
        return {"stars": it["stargazers_count"], "license": (it.get("license") or {}).get("spdx_id") or "sin licencia",
                "desc": it.get("description") or "", "updated": it["pushed_at"][:10], "archived": it.get("archived")}
    except Exception:
        return {}


def look(target):
    """→ kind, name, facts (dict), text (material to read)."""
    t = target.strip()
    m = re.match(r"(?:https?://github\.com/)?([\w.-]+)/([\w.-]+)(?:/([\w.-]+))?/?$", t)
    if m and not t.startswith("http") or (m and "github.com" in t):
        owner, repo, sub = m.group(1), m.group(2).removesuffix(".git"), m.group(3)
        if sub and sub not in ("tree", "blob"):            # owner/repo/skill
            for br in ("main", "master"):
                for path in (f"skills/{sub}/SKILL.md", f"{sub}/SKILL.md", f".claude/skills/{sub}/SKILL.md"):
                    try:
                        txt = get(f"https://raw.githubusercontent.com/{owner}/{repo}/{br}/{path}")
                        return "skill", f"{owner}/{repo}/{sub}", gh_meta(f"{owner}/{repo}"), txt
                    except Exception:
                        continue
        for br in ("main", "master"):
            try:
                txt = get(f"https://raw.githubusercontent.com/{owner}/{repo}/{br}/README.md")
                return "repo", f"{owner}/{repo}", gh_meta(f"{owner}/{repo}"), txt
            except Exception:
                continue
    if t.startswith("http"):
        return "página", t, {}, firecrawl(t)
    # just a name: try GitHub first, then the web
    import subprocess
    r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={t}", "-f", "sort=stars", "-f", "per_page=1"],
                       capture_output=True, text=True, timeout=60)
    try:
        full = json.loads(r.stdout)["items"][0]["full_name"]
        return look(full)
    except Exception:
        return "nombre", t, {}, ""


SHOT_JS = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
for (const [url,out,w] of JSON.parse(process.argv[1])){const p=await b.newPage({viewport:{width:w,height:900}});
try{await p.goto(url,{waitUntil:'networkidle',timeout:45000});}catch(e){}
await p.screenshot({path:out});require('fs').writeFileSync(out+'.txt',await p.innerText('body').catch(()=>''));await p.close();}
await b.close();})();"""


def compare(original, ours, out_dir, widths=(390, 1280)):
    """Public pages only. Screenshots of the original and ours at phone and desktop width, % of pixels that differ and
    how similar the visible text is. → markdown lines. Nothing is logged into and no block is bypassed."""
    import difflib, subprocess, tempfile
    from PIL import Image, ImageChops
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(u, str(out_dir / f"{tag}-{w}.png"), w) for w in widths for tag, u in (("original", original), ("nuestra", ours))]
    with tempfile.TemporaryDirectory() as d:     # node finds the preinstalled playwright from any folder
        subprocess.run(["node", "-e", SHOT_JS, json.dumps(jobs)], cwd=d, timeout=300, check=True)
    md = ["## Comparación con la nuestra", "", "| Ancho | Píxeles distintos | Texto parecido | Capturas |", "|---|---|---|---|"]
    for w in widths:
        a, b = (Image.open(out_dir / f"{t}-{w}.png").convert("RGB") for t in ("original", "nuestra"))
        b = b.resize(a.size)
        diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 40 else 0)
        pct = 100 * sum(diff.histogram()[255:]) / (a.size[0] * a.size[1])
        ta, tb = ((out_dir / f"{t}-{w}.png.txt").read_text() for t in ("original", "nuestra"))
        sim = 100 * difflib.SequenceMatcher(None, ta[:20000], tb[:20000]).ratio()
        md.append(f"| {w} px | {pct:.0f} % | {sim:.0f} % | original-{w}.png · nuestra-{w}.png |")
    md += ["", "_Se busca parecido en lo que HACE, no copiar el diseño: si los píxeles se parecen más de 70 %, revisa que no "
           "estemos copiando su marca o su arte._", ""]
    return md


def byox_tutorials(words, top=4, need=2):
    try:
        txt = get(BYOX)
    except Exception:
        return []
    out, cat = [], ""
    for ln in txt.splitlines():
        if ln.startswith("#### Build your own"):
            cat = ln.split("`")[1] if "`" in ln else ln[19:].strip()
        m = re.match(r"\*\s*\[\*\*([^*]+)\*\*:\s*_?([^\]]+?)_?\]\(([^)]+)\)", ln)
        hay = sum(w in (cat + " " + m.group(2)).lower() for w in words) if m and cat else 0
        if hay >= need or (m and cat and any(w == cat.lower().rstrip("s") or w == cat.lower() for w in words)):
            out.append(f"[{cat} · {m.group(2).strip()} ({m.group(1)})]({m.group(3)})")
    return out[:top]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--out", default=str(ROOT / "Claude" / "docs" / "reversa"))
    ap.add_argument("--compare", metavar="NUESTRA_URL", help="screenshots of the original (target URL) vs ours")
    ap.add_argument("--no-ai", action="store_true", help="only the facts, no AI-written sheet")
    a = ap.parse_args()
    kind, name, facts, txt = look(a.target)
    base = (name.split("/")[-1].replace("-", " ") + " " + (facts.get("desc") or txt[:400])).lower()
    words = [w for w in re.findall(r"[a-z]{4,}", base)
             if w not in ("this", "that", "with", "your", "from", "have", "will", "using", "github", "https", "license", "open",
                          "source", "free", "tool", "tools", "based", "desktop", "more", "into", "like", "best", "easy",
                          "simple", "fast", "powered", "platform", "local", "first", "and", "for")][:40]
    common = [w for w, _ in __import__("collections").Counter(words).most_common(6)]
    tut = byox_tutorials(common)
    try:
        import apis
        api_rows = [r for r in apis.search(" ".join(common[:4]), 6) if r["score"] >= 60][:4]
    except Exception:
        api_rows = []
    ficha = ""
    if not a.no_ai and txt:
        import ia_respaldo
        prompt = (
            "Eres un ingeniero que hace ingeniería inversa LIMPIA: entender qué hace algo y cómo, para construir una versión "
            "PROPIA desde cero (sin copiar código cerrado, imágenes, marcas ni saltarse pagos o bloqueos). Lee el material y "
            "escribe en español, claro y corto, con estos títulos exactos:\n"
            "## Qué hace\n## Entradas y salidas\n## Cómo funciona por dentro (pasos)\n## Lo que lo hace bueno\n"
            f"## Cómo haríamos la nuestra (usa SOLO estas herramientas que ya tenemos: {OUR_TOOLS}; pasos concretos)\n"
            "## Límites y cuidados (licencia, términos, qué NO copiar)\n\n"
            f"OBJETIVO: {name} ({kind}). Datos: {json.dumps(facts, ensure_ascii=False)}\nMATERIAL:\n{txt[:9000]}")
        r = ia_respaldo.preguntar(prompt, max_tokens=1400)
        ficha = (r.get("texto") or "") + (f"\n\n_Ficha escrita por: {r['proveedor']}_" if r.get("proveedor") else "")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]
    lic = facts.get("license", "?")
    md = [f"# Ingeniería inversa limpia: {name}", "",
          f"- **Tipo:** {kind} · **Estrellas:** {facts.get('stars', '—')} · **Licencia:** {lic} · **Último cambio:** {facts.get('updated', '—')}",
          f"- **Regla:** se entiende y se construye lo nuestro desde cero. "
          + ("⚠️ Sin licencia: NO se puede reutilizar su código (ni leerlo para copiar)." if lic == "sin licencia" else
             f"Su código tiene licencia {lic}: si algún día se reutiliza una parte, se respeta esa licencia."), "",
          ficha or "_(sin ficha de IA: corre sin --no-ai)_", "",
          "## Aprender a construirlo (build-your-own-x)", *([f"- {t}" for t in tut] or ["- No hay tutorial directo para esto."]), "",
          "## APIs gratis que ya hacen una parte (public-apis)",
          *([f"- [{r['name']}]({r['url']}) — {r['desc'][:100]} (llave: {r['auth']})" for r in api_rows] or ["- Ninguna directa."]), ""]
    if a.compare and a.target.startswith("http"):
        md += compare(a.target, a.compare, Path(a.out) / f"{slug}-capturas")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    dest = Path(a.out) / f"{slug}.md"
    dest.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nGuardada: {dest}")


if __name__ == "__main__":
    main()
