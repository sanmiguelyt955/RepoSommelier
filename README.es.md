# 🍷 RepoSommelier (español)

**El buscador inteligente de repos de GitHub para personas e IAs.** Dile lo que quieres hacer, **en cualquier idioma**, y te da **los mejores repos para tu necesidad**, del mejor al peor. Te explica por qué, te dice la verdad de la licencia y te avisa de lo importante.

> Un sumiller no te sirve el vino más caro: te sirve el mejor para *tu* platillo, *tu* gusto y *tu* presupuesto.

```bash
python3 reposommelier.py "hacer videos 3D animados con código"
python3 reposommelier.py "transcribir audio en español" --cpu --free --commercial   # sin GPU, gratis, deja ganar dinero
python3 reposommelier.py --verdict owner/repo good "nos funcionó"                     # le enseñas (good/bueno o bad/malo)
python3 reposommelier.py --history
```

## Qué hace
1. **Entiende** tu necesidad en cualquier idioma y escribe 6 búsquedas cortas con nombres de herramientas reales.
2. **Busca** en GitHub y **descarta** lo que no sirve: archivados, copias (forks), listas «awesome», sin código, abandonados y de juguete.
3. **Lee el README** de los 25 mejores: si se instala fácil, si tiene demo, si pide GPU o una API de pago, si tiene pruebas y si está hecho para agentes.
4. Un **juez** (Gemini) califica de 0 a 10 qué tanto te sirve cada repo **a ti**, usando tu perfil (`data/profile.json`: tu equipo, tus reglas y lo que ya tienes).
5. **Puntúa** de 0 a 100 y lo pone en un nivel: **Usar ya**, **Adaptar** o **Estudiar**.
6. Te da **3 recomendaciones**: el mejor, el mejor gratis sin GPU y la promesa nueva.
7. **Aprende** de tus veredictos.

## Bloqueos: lo que NO funciona donde estás HOY
```bash
python3 reposommelier.py "ver videos de YouTube" --where cloud --verify
python3 reposommelier.py "..." --blockers yt-dlp gpu cookies
```
- **Nunca borra:** los repos bloqueados salen en una segunda lista, «⛔ No funcionan donde estás HOY», con la razón.
- **Por búsqueda y por lugar:** perfiles `profiles/cloud.json` y `profiles/laptop.json` (o los tuyos en `data/profiles/`). Cada búsqueda empieza de cero.
- Si un repo usa algo bloqueado pero **puede funcionar sin eso**, se queda con un aviso.
- **`--verify`** prueba cada bloqueo una vez, sin saltarse nada. Si ya funciona, lo quita y te avisa.
- El **historial** guarda la fecha y la razón, y te avisa si un repo apartado antes ya se puede usar.

## Noticias y repos del momento
- `--news`: además de GitHub, lee lo que se comenta en Hacker News, Lobsters y dev.to (últimos 120 días).
- `--trending`: los repos del momento (últimos 7 días), revisados contra tu perfil. GitHub Trending bloquea servidores; su sustituto legítimo es la búsqueda oficial de GitHub.
- **X y Reddit** (donde más se comparten repos) bloquean servidores. Solo se leen por caminos permitidos y con tu propia clave: `FIRECRAWL_API_KEY` o `BRAVE_API_KEY` (buscadores que indexan publicaciones públicas), la API oficial de Reddit (gratis para uso personal) o la de X (de pago). Sin clave te lo dice; nunca raspa páginas ni usa cookies.
- Marca los repos con estrellas sospechosamente rápidas (a veces son falsas o trampas con malware).

## Plan B: sustitutos legítimos de lo bloqueado
Si un repo queda apartado, te dice cómo usarlo de todas formas **solo por caminos permitidos**: versión para CPU del mismo modelo (busca repos sustitutos, por ejemplo F5-TTS → F5-TTS-ONNX), modelo local en vez de API de pago, instalación directa en vez de Docker, o darle el archivo tú. Nunca propone proxies, trucos con cookies ni resolvedores de captcha.

## Modo cacería (`hunt.py`): busca una y otra vez hasta que algo funcione donde estás
Ronda tras ronda agrega búsquedas nuevas y lee más fuentes: búsqueda de repos y **búsqueda de código** de GitHub (encuentra repos por lo que su código hace de verdad), npm, Hugging Face Spaces, Hacker News (historias y comentarios), Lobsters, dev.to y X/Reddit con clave. Le dices la **evidencia** de que funciona (`--works-if`) y se detiene en cuanto encuentra; si no hay repo, busca **conectores** con MCPSommelier.

Responde en el idioma en que preguntes; también puedes elegirlo con `--lang es`.

**Seguridad:** solo **lee** datos públicos. Nunca clona, instala ni corre lo que encuentra. Revisa el código antes de usar cualquier repo.

## Alternativas gratis a un producto de paga
```bash
python3 reposommelier.py --alternativa Loom          # o simplemente: "quiero dejar de pagar Loom"
python3 reposommelier.py "quiero dejar de pagar Notion, Canva y Calendly"   # varias apps: una búsqueda por cada una
```
Detecta «alternativa a X / dejar de pagar X / parar de pagar X / replace X», busca en GitHub y en openalternative.co,
y pone primero los proyectos probados (las estrellas pesan más; los nuevos con menos de 20 estrellas bajan; los que solo
comparten el nombre se van abajo). Cada reemplazo real lleva 🔁.

## 🧰 Kit para una meta (los tres buscadores juntos)
`kit.py` convierte una meta en un kit completo: la parte en pasos y en cada paso da **solo lo que hace falta**
(📦 repo, 🔌 conector, 🎓 skill o 🤖 nada si la IA lo hace sola). Respeta tus condiciones: **gratis** y **para monetizar**
(marca ⛔ las licencias no comerciales).
```bash
python3 kit.py "quiero hacer videos animados gratis con IA y publicarlos en YouTube para monetizarlos" --where cloud
```

## bottleneck.py — encuentra tu cuello de botella y el kit que lo arregla

Los tres buscadores ya no solo buscan cuando les pides: `bottleneck.py` lee lo que dices, tus notas o registros y el historial de los buscadores. Encuentra qué te frena o te bloquea, lo ordena y arma con `kit.py` el kit que arregla cada cuello. Detecta 10 tipos:
- cuotas;
- bloqueos de plataforma;
- trabajo manual;
- esperas;
- disco o GPU;
- inicios de sesión;
- no estar encendido 24/7;
- coordinación;
- resultados malos;
- costo.

```
python3 bottleneck.py "Gemini me da 429, cada video lo bajo a mano"     # lo que dices
python3 bottleneck.py --notas ~/notas ~/proyecto/docs                    # lo encuentra en tus notas
python3 bottleneck.py "..." --run 2 --no-gemini                          # y arma el kit de los 2 primeros
```

**Cómo cuenta:**
- Una línea de tus notas solo cuenta si además dice que algo falló. Una nota que solo describe algo no es tu cuello.
- Lo que tú dices pesa 5 veces más.

**Seguridad:**
- Para los bloqueos de plataforma solo busca rutas oficiales o autorizadas. Nunca busca cómo saltarse un bloqueo.
- Solo lee: nunca instala ni ejecuta lo que encuentra.

## solutions.py — varias soluciones excelentes para tu problema

```
python3 solutions.py "YouTube bloquea las descargas desde la nube"
python3 solutions.py "..." --no n8n "de pago"    # «no quiero n8n», «nada de pago»: fuera, y entra la siguiente al mismo nivel
python3 solutions.py "..." --more                # más opciones; recuerda lo que ya te mostró
python3 solutions.py --bottleneck 1 --notas ~/notas
```

Ataca el problema por **caminos distintos**: un conector, tu propio repo, una skill, automatizarlo, una herramienta alternativa, un servidor MCP, una herramienta de comandos, una librería y lo que arregla ese tipo de cuello. De cada camino se queda con la mejor herramienta que funcione.

**Cómo ordena:** de la mejor a la menos buena, pero solo pasan las que están cerca de la mejor (`--gap`, 20 puntos). No baja la vara para rellenar.

**Nunca dice «ya no hay más ideas»:** si se le acaban, busca con otras palabras y otros enfoques, y siempre ofrece `--more`.

**Seguridad:**
- Nunca recomienda material filtrado, cracks ni jailbreaks.
- Para bloqueos de plataforma solo propone rutas oficiales o autorizadas.

**Dos fases (revisión de tu IA), igual que kit.py:**
1. `solutions.py "..." --save cand.json` busca, verifica, guarda todos los candidatos e imprime una hoja de revisión.
2. Tu IA decide qué queda: `solutions.py --from cand.json --review '{"order": [...], "drop": [...], "why": {...}, "add": [...]}'`.

En la lista final, 🔎 es lo encontrado y verificado, y 🧠 son las ideas que agregó la IA.

## improve.py — recomendaciones que no pediste

`python3 improve.py [--notas ...] [--top 3] [--no-check]` lee tus notas y el historial de los buscadores. Sin que preguntes, te dice:
- **El otro día:** qué quedó pendiente y cómo retomarlo.
- **Lo que usas:** qué herramientas tuyas se abandonaron, con el comando para buscar una alternativa.
- **Por si lo ocupamos:** problemas que aparecen en tus notas aunque no los hayas preguntado.
- **Búsquedas viejas:** las que quizá ya tengan algo mejor.
- **Ideas de la nada:**
  - repos que nacieron esta semana sobre tus temas (salta los que crecen demasiado rápido sin licencia y las apps solo de Windows);
  - combinaciones de dos herramientas tuyas que nunca has juntado.

## apis.py (4.º buscador) y reverse.py (ingeniería inversa limpia)

- `apis.py "necesidad"` busca APIs públicas gratis en la lista de public-apis (unas 2,500), primero las que no piden llave. `kit.py`, `solutions.py` y `bottleneck.py` ya las usan como el tipo 🌐 `api`.
- `reverse.py <repo | dueño/repo/skill | url | nombre>`:
  1. Lee el material público.
  2. Agrega tutoriales de «construye tu propio X» y APIs gratis relacionadas.
  3. Con el respaldo de IA escribe una ficha: qué hace, cómo funciona, qué lo hace bueno, cómo haríamos la NUESTRA con nuestras herramientas y sus límites (licencia, nunca copiar código cerrado).
  
  La ficha se guarda en `../Claude/docs/reversa/`.
- `improve.py` ahora también lee la bitácora (`../Claude/registros/errores.jsonl`, que se llena con `herramientas/bitacora.py`). Recomienda arreglar de raíz los errores que se repiten.
