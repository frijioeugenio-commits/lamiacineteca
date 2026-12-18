import os
import json
import re

# ==============================================================================
# CONFIGURAZIONE SFONDI (GIF / IMMAGINI)
# ==============================================================================
DURATA_SFONDO = 8        # Secondi di permanenza per ciascuna GIF
OPACITA_SFONDO = 0.28    # Visibilita' dello sfondo (da 0.05 a 1.0)
DISSOLVENZA_SFONDO = 1.8 # Secondi di dissolvenza incrociata tra una GIF e l'altra
SFOCATURA_SFONDO = 0     # Sfocatura in pixel (0 = nitida)

# Generi che aprono direttamente la libreria 3D Tesseract (Three.js) a 360 gradi
GENERI_TESSERACT = ("fantascienza", "sci-fi", "science fiction")
GENERI_LALALAND = ("musical", "la la land")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILM_DIR = os.path.join(BASE_DIR, "film")
OUTPUT_HTML = os.path.join(BASE_DIR, "index.html")
ESTENSIONI_SFONDO = (".gif", ".webp", ".jpg", ".jpeg", ".png")


def trova_sfondi(poster_usati=None):
    poster_usati = set(poster_usati or [])
    sfondi = []
    gia_presenti = set()

    def aggiungi(rel_path):
        if rel_path and rel_path not in gia_presenti and rel_path not in poster_usati:
            sfondi.append(rel_path)
            gia_presenti.add(rel_path)

    if os.path.isdir(BASE_DIR):
        for nome in sorted(os.listdir(BASE_DIR)):
            full = os.path.join(BASE_DIR, nome)
            if not os.path.isfile(full) or nome.startswith("."):
                continue
            low = nome.lower()
            if low.endswith(".gif") or (low.startswith("sfondo") and low.endswith(ESTENSIONI_SFONDO)):
                aggiungi(nome)

    sfondi_dir = os.path.join(BASE_DIR, "sfondi")
    if os.path.isdir(sfondi_dir):
        for nome in sorted(os.listdir(sfondi_dir)):
            full = os.path.join(sfondi_dir, nome)
            low = nome.lower()
            if os.path.isfile(full) and not low.startswith(".") and low.endswith(ESTENSIONI_SFONDO):
                aggiungi(f"sfondi/{nome}")

    if os.path.isdir(FILM_DIR):
        for nome in sorted(os.listdir(FILM_DIR)):
            full = os.path.join(FILM_DIR, nome)
            low = nome.lower()
            rel = f"film/{nome}"
            if not os.path.isfile(full) or low.startswith("."):
                continue
            if low.endswith(".gif") or (low.startswith("sfondo") and low.endswith(ESTENSIONI_SFONDO)):
                aggiungi(rel)

    return sfondi


def risolvi_poster(poster_val, md_dir):
    if not poster_val:
        return ""
    p = poster_val.strip().strip('"').strip("'")
    if not p or p.startswith(("http://", "https://", "data:")):
        return p

    candidati = [
        os.path.join(md_dir, p),
        os.path.join(BASE_DIR, p),
        os.path.join(FILM_DIR, p),
        os.path.join(BASE_DIR, "posters", p),
        os.path.join(BASE_DIR, "img", p),
    ]
    for cand in candidati:
        if os.path.isfile(cand):
            return os.path.relpath(cand, BASE_DIR).replace(os.sep, "/")

    if not p.startswith("film/"):
        return "film/" + p
    return p


def trova_file_markdown():
    trovati = []
    visti = set()

    for sub in ("film", "films", "recensioni"):
        sub_dir = os.path.join(BASE_DIR, sub)
        if os.path.isdir(sub_dir):
            for root, _, files in os.walk(sub_dir):
                for nome in sorted(files):
                    if nome.startswith(".") or not nome.lower().endswith(".md"):
                        continue
                    full = os.path.abspath(os.path.join(root, nome))
                    if full not in visti:
                        visti.add(full)
                        trovati.append(full)

    if os.path.isdir(BASE_DIR):
        for nome in sorted(os.listdir(BASE_DIR)):
            if nome.startswith(".") or not nome.lower().endswith(".md"):
                continue
            if nome.lower() in ("readme.md", "note.md", "appunti.md"):
                continue
            full = os.path.abspath(os.path.join(BASE_DIR, nome))
            if os.path.isfile(full) and full not in visti:
                visti.add(full)
                trovati.append(full)

    return trovati


def leggi_film(percorso):
    with open(percorso, "r", encoding="utf-8") as f:
        testo = f.read().strip()

    slug = os.path.splitext(os.path.basename(percorso))[0]
    dati = {
        "id": slug,
        "titolo": slug.replace("-", " ").replace("_", " ").title(),
        "regista": "Regista sconosciuto",
        "anno": "",
        "genere": "Cinema",
        "voto": 0.0,
        "poster": "",
        "tag": []
    }
    recensione = testo

    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", testo, re.DOTALL)
    if m:
        meta, recensione = m.group(1), m.group(2).strip()
        for riga in meta.splitlines():
            if ":" in riga:
                k, v = [x.strip() for x in riga.split(":", 1)]
                k = k.lower()
                v_clean = v.strip().strip('"').strip("'")
                if not v_clean:
                    continue
                if k in ("titolo", "title"):
                    dati["titolo"] = v_clean
                elif k in ("regista", "director"):
                    dati["regista"] = v_clean
                elif k in ("anno", "year"):
                    dati["anno"] = v_clean
                elif k in ("genere", "genre"):
                    dati["genere"] = v_clean
                elif k in ("voto", "rating"):
                    try:
                        dati["voto"] = max(0.0, min(10.0, float(v_clean.replace(",", "."))))
                    except ValueError:
                        dati["voto"] = 0.0
                elif k in ("poster", "cover", "immagine", "locandina"):
                    dati["poster"] = v_clean
                elif k in ("tag", "tags"):
                    dati["tag"] = [t.strip().lstrip("#") for t in v_clean.split(",") if t.strip()]

    dati["poster"] = risolvi_poster(dati["poster"], os.path.dirname(percorso))
    dati["recensione"] = recensione
    return dati


def trova_collina():
    """Cerca film/collina.jpg (o .png/.webp) e legge film/collina.txt (zona del cielo dove mettere le stelle)."""
    if not os.path.isdir(FILM_DIR):
        return None
    img = ""
    for nome in sorted(os.listdir(FILM_DIR)):
        low = nome.lower()
        if low.startswith("collina") and low.endswith((".jpg", ".jpeg", ".png", ".webp")):
            img = "film/" + nome
            break
    if not img:
        return None
    cielo = None
    buio = None
    txt = os.path.join(FILM_DIR, "collina.txt")
    if os.path.isfile(txt):
        with open(txt, "r", encoding="utf-8") as f:
            for riga in f:
                riga = riga.split("#", 1)[0].strip()
                if ":" not in riga:
                    continue
                nome, valori = [x.strip() for x in riga.split(":", 1)]
                chiave = nome.lower()
                if chiave == "buio":
                    try:
                        buio = max(0.0, min(0.95, float(valori.replace(",", "."))))
                    except ValueError:
                        pass
                elif chiave == "cielo":
                    try:
                        v = [float(x) for x in valori.split(",")]
                    except ValueError:
                        continue
                    if len(v) == 4:
                        x1, y1, x2, y2 = [max(0.0, min(100.0, n)) for n in v]
                        if x2 > x1 and y2 > y1:
                            cielo = [x1, y1, x2, y2]
    impostate = cielo is not None
    if cielo is None:
        cielo = [6.0, 4.0, 94.0, 36.0]
    return {"img": img, "cielo": cielo, "impostate": impostate, "buio": buio}


HTML = r"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>lamiacineteca</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js" onerror="var s=document.createElement('script');s.src='https://unpkg.com/three@0.160.0/build/three.min.js';document.head.appendChild(s);"></script>
<style>
  :root {
    --bg: #06070a;
    --surface: rgba(14, 16, 22, 0.92);
    --surface-solid: #0f1117;
    --gold: #e6b85c;
    --amber: #ffbe55;
    --text: #f3f4f6;
    --muted: rgba(243, 244, 246, 0.56);
    --border: rgba(255, 255, 255, 0.14);
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --serif: Georgia, "Times New Roman", Times, serif;
    --pixel: 'Press Start 2P', monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%;
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    overflow: hidden;
    -webkit-tap-highlight-color: transparent;
  }

  .bg-layer {
    position: fixed;
    inset: -20px;
    width: calc(100% + 40px);
    height: calc(100% + 40px);
    object-fit: cover;
    z-index: 0;
    opacity: 0;
    pointer-events: none;
    will-change: opacity, transform, filter;
    transform-origin: center center;
  }

  canvas#warpCanvas {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 1;
    pointer-events: none;
    opacity: 0;
  }

  canvas#space {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 2;
    cursor: grab;
    touch-action: none;
  }
  canvas#space:active { cursor: grabbing; }

  /* COLLINA LA LA LAND AL TRAMONTO: SCENA SVG INTERATTIVA */
  #lalalandView {
    position: fixed;
    inset: 0;
    z-index: 18;
    display: none;
    opacity: 0;
    transition: opacity 0.45s ease;
    background: #140b24;
  }
  #lalalandView.open { display: block; }
  #lalalandView.visible { opacity: 1; }
  #lalalandMount {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    touch-action: manipulation;
  }
  #lalalandMount svg { display: block; width: 100%; height: 100%; }

  /* figure della collina: scure, si illuminano al clic */
  #lalalandMount .fig { cursor: pointer; outline: none; }
  #lalalandMount .fig .s { fill: #04010a; stroke: #04010a; stroke-width: 1; transition: fill 0.7s ease, stroke 0.7s ease; }
  #lalalandMount .fig .l { fill: none; stroke: #04010a; stroke-linecap: round; stroke-linejoin: round; transition: stroke 0.7s ease; }
  #lalalandMount .fig .alone { opacity: 0; transition: opacity 0.8s ease; pointer-events: none; }
  #lalalandMount .fig .et {
    opacity: 0;
    transition: opacity 0.3s ease;
    fill: #ffe9c9;
    stroke: #04010a;
    stroke-width: 3;
    paint-order: stroke;
    font-family: var(--serif);
    text-anchor: middle;
    pointer-events: none;
  }
  @media (hover: hover) {
    #lalalandMount .fig:hover .s { fill: #2e1a52; stroke: #2e1a52; }
    #lalalandMount .fig:hover .l { stroke: #2e1a52; }
    #lalalandMount .fig:hover .alone { opacity: 0.35; }
    #lalalandMount .fig:hover .et { opacity: 1; }
  }
  #lalalandMount .fig:focus-visible .s { fill: #2e1a52; stroke: #2e1a52; }
  #lalalandMount .fig:focus-visible .l { stroke: #2e1a52; }
  #lalalandMount .fig:focus-visible .alone { opacity: 0.5; }
  #lalalandMount .fig:focus-visible .et { opacity: 1; }
  #lalalandMount .fig.acceso .s { fill: #ffe2b4; stroke: #ffe2b4; }
  #lalalandMount .fig.acceso .l { stroke: #ffe2b4; }
  #lalalandMount .fig.acceso .alone { opacity: 1; }
  #lalalandMount .fig.acceso .et { opacity: 1; }

  #lalalandMount .stella { animation: lala-tw 4s ease-in-out infinite; }
  #lalalandMount .luce.tw { animation: lala-tw 3s ease-in-out infinite; }
  #lalalandMount .lampada { animation: lala-flicker 5s ease-in-out infinite; }
  #lalalandMount .fig .respiro { transform-box: fill-box; transform-origin: 50% 100%; }
  #lalalandMount .fig.coppia .respiro { animation: lala-dondola 4.5s ease-in-out infinite; }
  @keyframes lala-tw { 0%, 100% { opacity: 0.25; } 50% { opacity: 1; } }
  @keyframes lala-flicker { 0%, 100% { opacity: 0.9; } 40% { opacity: 1; } 55% { opacity: 0.8; } }
  @keyframes lala-dondola { 0%, 100% { transform: rotate(-0.8deg); } 50% { transform: rotate(0.8deg); } }
  @media (prefers-reduced-motion: reduce) { #lalalandMount * { animation: none !important; } }

  .lala-vignette {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: radial-gradient(ellipse at center, transparent 64%, rgba(16, 8, 28, 0.28) 100%);
    z-index: 19;
  }
  .lala-hud-top {
    position: fixed;
    top: 72px;
    left: 26px;
    right: 26px;
    z-index: 24;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    pointer-events: none;
  }
  .lala-hud-left, .lala-hud-right {
    display: flex;
    align-items: center;
    gap: 10px;
    pointer-events: auto;
  }
  .lala-badge {
    background: rgba(25, 13, 42, 0.82);
    border: 1px solid rgba(255, 158, 175, 0.45);
    backdrop-filter: blur(8px);
    padding: 7px 13px;
    border-radius: 999px;
    font-family: var(--mono);
    font-size: 0.7rem;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: #ffd1dc;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .lala-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #ff9eb5;
    box-shadow: 0 0 10px #ff9eb5;
  }
  .lala-hud-bottom {
    position: fixed;
    left: 26px;
    right: 26px;
    bottom: 22px;
    z-index: 24;
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    pointer-events: none;
  }
  .lala-hint {
    font-family: var(--mono);
    font-size: 0.72rem;
    line-height: 1.6;
    color: rgba(255, 235, 245, 0.85);
    text-shadow: 0 2px 10px rgba(10, 4, 22, 0.95);
  }

  /* collina con immagine: i due attori */
  #lalalandMount .fig .lampo { opacity: 0; transition: opacity 0.8s ease; pointer-events: none; }
  @media (hover: hover) {
    #lalalandMount .fig:hover .lampo { opacity: 0.4; }
  }
  #lalalandMount .fig:focus-visible .lampo { opacity: 0.5; }
  #lalalandMount .fig.acceso .lampo { opacity: 1; }
  #lalalandMount .fig .ombra { transition: opacity 0.8s ease; pointer-events: none; }
  @media (hover: hover) { #lalalandMount .fig:hover .ombra { opacity: 0.55; } }
  #lalalandMount .fig.acceso .ombra { opacity: 0; }
  .lala-coord {
    position: fixed; left: 50%; top: 130px; transform: translateX(-50%); z-index: 30;
    max-width: min(92vw, 540px); background: rgba(10, 4, 20, 0.92);
    border: 1px solid rgba(255, 158, 175, 0.45); border-radius: 10px; padding: 10px 14px;
    font-family: var(--mono); font-size: 0.72rem; line-height: 1.6; color: #ffe9c9; pointer-events: none;
  }

  /* stelle dei film nel cielo della collina */
  #lalalandMount .stella-film .corpo {
    fill: #ffe9b8; stroke: #fff6dc; stroke-width: 1; stroke-linejoin: round;
    transform-box: fill-box; transform-origin: center;
    transition: transform 0.5s ease, fill 0.5s ease;
  }
  #lalalandMount .stella-film .pulsa {
    transform-box: fill-box; transform-origin: center;
    animation: lala-pulsa 5s ease-in-out infinite;
  }
  #lalalandMount .stella-film .alone { opacity: 0.5; }
  @media (hover: hover) {
    #lalalandMount .stella-film:hover .corpo { transform: scale(1.3); }
    #lalalandMount .stella-film:hover .alone { opacity: 0.9; }
  }
  #lalalandMount .stella-film:focus-visible .corpo { transform: scale(1.3); }
  #lalalandMount .stella-film:focus-visible .alone { opacity: 0.9; }
  #lalalandMount .stella-film.acceso .corpo { transform: scale(1.55); fill: #fff3cf; }
  #lalalandMount .stella-film.acceso .alone { opacity: 1; }
  @keyframes lala-pulsa { 0%, 100% { transform: scale(0.94); opacity: 0.75; } 50% { transform: scale(1.1); opacity: 1; } }

  /* LIBRERIA TESSERACT 3D WEBGL (THREE.JS) A 360 GRADI */
  #tesseractView {
    position: fixed;
    inset: 0;
    z-index: 18;
    display: none;
    opacity: 0;
    transition: opacity 0.45s ease;
    background: #060402;
  }
  #tesseractView.open {
    display: block;
  }
  #tesseractView.visible {
    opacity: 1;
  }
  #tesseractMount {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    cursor: grab;
    touch-action: none;
  }
  #tesseractMount:active {
    cursor: grabbing;
  }
  #tesseractMount canvas {
    display: block;
    width: 100% !important;
    height: 100% !important;
  }
  .tess-vignette {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: radial-gradient(circle at center, transparent 54%, rgba(3, 2, 1, 0.72) 100%);
    z-index: 19;
  }
  .tess-hover-pill {
    position: fixed;
    left: 50%;
    bottom: 76px;
    transform: translateX(-50%);
    z-index: 24;
    background: rgba(16, 11, 6, 0.9);
    border: 1px solid rgba(255, 195, 95, 0.65);
    backdrop-filter: blur(10px);
    color: #ffe8bd;
    font-family: var(--serif);
    font-size: 1rem;
    padding: 8px 20px;
    border-radius: 999px;
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.18s ease;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.85);
    white-space: nowrap;
  }
  .tess-hover-pill.show {
    opacity: 1;
  }
  .tess-hud-top {
    position: fixed;
    top: 72px;
    left: 26px;
    right: 26px;
    z-index: 24;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    pointer-events: none;
  }
  .tess-hud-left, .tess-hud-right {
    display: flex;
    align-items: center;
    gap: 10px;
    pointer-events: auto;
  }
  .tess-badge {
    background: rgba(18, 13, 7, 0.78);
    border: 1px solid rgba(255, 190, 85, 0.38);
    backdrop-filter: blur(8px);
    padding: 7px 13px;
    border-radius: 999px;
    font-family: var(--mono);
    font-size: 0.7rem;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: var(--amber);
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .tess-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--amber);
    box-shadow: 0 0 10px var(--amber);
  }
  .tess-btn {
    background: rgba(18, 13, 7, 0.82);
    border: 1px solid rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(8px);
    color: var(--text);
    font-family: var(--mono);
    font-size: 0.72rem;
    letter-spacing: 1px;
    text-transform: uppercase;
    padding: 7px 13px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .tess-btn:hover {
    border-color: var(--amber);
    color: var(--amber);
  }
  .tess-hud-bottom {
    position: fixed;
    left: 26px;
    right: 26px;
    bottom: 22px;
    z-index: 24;
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    pointer-events: none;
  }
  .tess-hint {
    font-family: var(--mono);
    font-size: 0.72rem;
    line-height: 1.6;
    color: rgba(255, 232, 196, 0.75);
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.95);
  }
  .tess-compass {
    font-family: var(--mono);
    font-size: 0.7rem;
    letter-spacing: 1.2px;
    color: rgba(255, 190, 85, 0.88);
    background: rgba(14, 10, 6, 0.78);
    border: 1px solid rgba(255, 190, 85, 0.28);
    padding: 5px 11px;
    border-radius: 999px;
  }

  header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 25;
    padding: 20px 26px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    pointer-events: none;
  }
  .brand {
    font-family: var(--pixel);
    font-size: 0.92rem;
    font-weight: 400;
    letter-spacing: 1.5px;
    color: var(--text);
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.85);
    pointer-events: auto;
    cursor: pointer;
    user-select: none;
  }
  nav {
    display: flex;
    align-items: center;
    gap: 18px;
    pointer-events: auto;
  }
  .nav-btn {
    background: none;
    border: none;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.78rem;
    letter-spacing: 1.6px;
    text-transform: uppercase;
    cursor: pointer;
    padding: 4px 2px;
    transition: color 0.2s;
    display: flex;
    align-items: center;
  }
  .nav-btn:hover, .nav-btn.active { color: var(--text); }
  .nav-btn svg { width: 16px; height: 16px; stroke: currentColor; }

  .search-bar {
    position: fixed;
    top: 66px;
    right: 26px;
    z-index: 30;
    display: none;
    align-items: center;
    gap: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    backdrop-filter: blur(12px);
    padding: 8px 12px;
    border-radius: 8px;
  }
  .search-bar.open { display: flex; }
  .search-bar input {
    background: none;
    border: none;
    color: var(--text);
    font-family: var(--mono);
    font-size: 0.82rem;
    width: 210px;
    outline: none;
  }
  .search-clear {
    background: none;
    border: none;
    color: var(--muted);
    cursor: pointer;
    font-size: 0.9rem;
  }

  /* VISTA CARTELLA GENERE (griglia classica) */
  #genreView {
    position: fixed;
    inset: 0;
    z-index: 19;
    background: rgba(6, 7, 10, 0.56);
    backdrop-filter: blur(6px);
    padding: 84px 26px 48px;
    overflow-y: auto;
    display: none;
    opacity: 0;
    transition: opacity 0.35s ease;
  }
  #genreView.open {
    display: block;
  }
  #genreView.visible {
    opacity: 1;
  }
  .genre-inner {
    max-width: 1040px;
    margin: 0 auto;
  }
  .genre-topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 22px;
  }
  .genre-actions-left {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .back-space-btn {
    background: rgba(14, 16, 22, 0.82);
    border: 1px solid rgba(230, 184, 92, 0.42);
    color: var(--gold);
    font-family: var(--mono);
    font-size: 0.75rem;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    padding: 8px 14px;
    border-radius: 999px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    transition: all 0.2s ease;
  }
  .back-space-btn:hover {
    background: var(--gold);
    color: #090b10;
  }
  .enter-tess-btn {
    background: rgba(255, 190, 85, 0.14);
    border: 1px solid rgba(255, 190, 85, 0.45);
    color: var(--amber);
    font-family: var(--mono);
    font-size: 0.72rem;
    letter-spacing: 1.1px;
    text-transform: uppercase;
    padding: 8px 13px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .enter-tess-btn:hover {
    background: var(--amber);
    color: #090b10;
  }
  .genre-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .genre-jump-pill {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--border);
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.68rem;
    letter-spacing: 1px;
    text-transform: uppercase;
    padding: 5px 10px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.2s;
  }
  .genre-jump-pill:hover {
    border-color: rgba(255, 255, 255, 0.35);
    color: var(--text);
  }
  .genre-jump-pill.current {
    border-color: var(--gold);
    color: var(--gold);
    background: rgba(230, 184, 92, 0.12);
  }

  .genre-hero {
    border-bottom: 1px solid var(--border);
    padding-bottom: 18px;
    margin-bottom: 26px;
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
  }
  .genre-kicker {
    font-family: var(--mono);
    font-size: 0.7rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 6px;
  }
  .genre-hero h1 {
    font-family: var(--serif);
    font-size: 2.2rem;
    font-weight: 400;
    color: #ffffff;
    line-height: 1.15;
  }
  .genre-stats {
    font-family: var(--mono);
    font-size: 0.76rem;
    color: var(--muted);
  }

  .folder-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
    gap: 22px;
  }
  .folder-card {
    background: rgba(13, 15, 21, 0.82);
    border: 1px solid rgba(255, 255, 255, 0.13);
    border-radius: 12px;
    overflow: hidden;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
  }
  .folder-card:hover {
    transform: translateY(-5px);
    border-color: var(--gold);
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.72), 0 0 22px rgba(230, 184, 92, 0.22);
  }
  .folder-poster-wrap {
    position: relative;
    width: 100%;
    aspect-ratio: 2 / 3;
    background: linear-gradient(145deg, #231b2e, #0f1219);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .folder-poster-wrap img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.35s ease;
  }
  .folder-card:hover .folder-poster-wrap img {
    transform: scale(1.04);
  }
  .folder-poster-fallback {
    padding: 18px;
    text-align: center;
    font-family: var(--serif);
    font-size: 1.15rem;
    color: rgba(255, 255, 255, 0.85);
  }
  .folder-pop-badge {
    position: absolute;
    right: 10px;
    bottom: 10px;
    background: rgba(8, 10, 15, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(6px);
    border-radius: 8px;
    padding: 4px 7px;
    display: flex;
    align-items: center;
    gap: 5px;
  }
  .folder-pop-badge svg {
    width: 24px;
    height: 20px;
    display: block;
  }
  .folder-card-body {
    padding: 14px 15px 16px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    flex: 1;
  }
  .folder-card-title {
    font-size: 1rem;
    font-weight: 600;
    color: #ffffff;
    line-height: 1.3;
  }
  .folder-card-meta {
    font-family: var(--mono);
    font-size: 0.72rem;
    color: var(--muted);
  }
  .folder-card-excerpt {
    font-size: 0.83rem;
    line-height: 1.5;
    color: rgba(229, 231, 235, 0.78);
    margin-top: 4px;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  #listView {
    position: fixed;
    inset: 0;
    z-index: 20;
    background: rgba(6, 7, 10, 0.94);
    backdrop-filter: blur(14px);
    padding: 86px 26px 40px;
    overflow-y: auto;
    display: none;
  }
  #listView.open { display: block; }
  .list-inner {
    max-width: 820px;
    margin: 0 auto;
  }
  .list-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
    margin-bottom: 18px;
    font-family: var(--mono);
    font-size: 0.75rem;
    letter-spacing: 1.4px;
    color: var(--muted);
    text-transform: uppercase;
  }
  .list-row {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 12px 10px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    cursor: pointer;
    border-radius: 8px;
    transition: background 0.2s;
  }
  .list-row:hover { background: rgba(255, 255, 255, 0.05); }
  .list-thumb {
    width: 42px;
    height: 62px;
    border-radius: 4px;
    object-fit: cover;
    background: #171a22;
    border: 1px solid var(--border);
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: var(--mono);
    font-size: 0.65rem;
    color: var(--muted);
    text-align: center;
    padding: 2px;
  }
  .list-main { flex: 1; min-width: 0; }
  .list-title {
    font-size: 1rem;
    font-weight: 600;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .list-sub {
    font-family: var(--mono);
    font-size: 0.74rem;
    color: var(--muted);
    margin-top: 4px;
  }
  .list-pop svg { width: 32px; height: 26px; display: block; }

  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 40;
    background: rgba(0, 0, 0, 0.82);
    backdrop-filter: blur(8px);
    display: none;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }
  .backdrop.open { display: flex; }
  .modal {
    background: var(--surface-solid);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 14px;
    max-width: 640px;
    width: 100%;
    padding: 28px;
    position: relative;
    max-height: 86vh;
    overflow-y: auto;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9);
  }
  .close-btn {
    position: absolute;
    top: 18px;
    right: 18px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid var(--border);
    color: var(--text);
    width: 32px;
    height: 32px;
    border-radius: 50%;
    cursor: pointer;
    font-size: 0.95rem;
  }
  .close-btn:hover { border-color: var(--gold); color: var(--gold); }

  .modal-top {
    display: flex;
    gap: 20px;
    align-items: flex-start;
  }
  .modal-poster {
    width: 112px;
    height: 168px;
    border-radius: 8px;
    object-fit: cover;
    border: 1px solid var(--border);
    flex-shrink: 0;
    background: #161922;
  }
  .modal-info { flex: 1; padding-right: 26px; }
  .modal-info h2 {
    font-family: var(--serif);
    font-size: 1.55rem;
    font-weight: 400;
    color: #fff;
    line-height: 1.25;
  }
  .modal-meta {
    font-family: var(--mono);
    font-size: 0.78rem;
    color: var(--muted);
    margin-top: 8px;
    line-height: 1.5;
  }
  .modal-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 10px;
  }
  .tag-pill {
    font-family: var(--mono);
    font-size: 0.68rem;
    color: var(--gold);
    background: rgba(230, 184, 92, 0.1);
    border: 1px solid rgba(230, 184, 92, 0.25);
    padding: 2px 8px;
    border-radius: 4px;
  }
  .modal-pop {
    margin-top: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .modal-pop svg { width: 38px; height: 32px; display: block; }
  .modal-review {
    margin-top: 20px;
    padding-top: 18px;
    border-top: 1px solid rgba(255, 255, 255, 0.1);
    font-size: 0.98rem;
    line-height: 1.75;
    color: #e5e7eb;
    white-space: pre-line;
  }

  @media (max-width: 540px) {
    header { padding: 16px 18px; }
    .brand { font-size: 0.74rem; letter-spacing: 1px; }
    .modal-top { flex-direction: column; }
    .modal-poster { width: 96px; height: 144px; }
    .folder-grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 14px; }
    .genre-hero h1 { font-size: 1.7rem; }
    .tess-hud-top { top: 62px; left: 16px; right: 16px; }
    .tess-hud-bottom { left: 16px; right: 16px; bottom: 14px; }
  }
</style>
</head>
<body>

<img id="bgA" class="bg-layer" alt="">
<img id="bgB" class="bg-layer" alt="">
<canvas id="warpCanvas"></canvas>
<canvas id="space"></canvas>

<!-- COLLINA LA LA LAND AL TRAMONTO: SCENA SVG INTERATTIVA -->
<div id="lalalandView">
  <div id="lalalandMount"></div>
  <div class="lala-vignette"></div>
  <div class="lala-hud-top">
    <div class="lala-hud-left">
      <button class="back-space-btn" id="exitLalaBtn">← Torna allo spazio</button>
      <div class="lala-badge"><span class="lala-dot"></span><span id="lalaGenreLabel">LA LA LAND • MUSICAL</span></div>
    </div>
    <div class="lala-hud-right">
      <button class="tess-btn" id="lalaToGridBtn">Vista Griglia</button>
    </div>
  </div>
  <div class="lala-hud-bottom">
    <div class="lala-hint">
      Le figure sulla collina sono i tuoi film, ancora al buio.<br>
      Clicca (o tocca) una figura per accenderla e aprire la recensione.
    </div>
  </div>
</div>

<!-- LIBRERIA 3D TESSERACT WEBGL (THREE.JS) A 360 GRADI -->
<div id="tesseractView">
  <div id="tesseractMount"></div>
  <div class="tess-vignette"></div>
  <div class="tess-hover-pill" id="tessHoverPill"></div>
  <div class="tess-hud-top">
    <div class="tess-hud-left">
      <button class="back-space-btn" id="exitTesseractBtn">← Torna allo spazio</button>
      <div class="tess-badge"><span class="tess-dot"></span><span id="tessGenreLabel">TESSERACT 360°</span></div>
    </div>
    <div class="tess-hud-right">
      <button class="tess-btn" id="tessResetCamBtn">Centra vista</button>
      <button class="tess-btn" id="tessToGridBtn">Vista Griglia</button>
    </div>
  </div>
  <div class="tess-hud-bottom">
    <div class="tess-hint">
      Passa il mouse sui libri dorati negli scaffali per estrarre la copertina • Clicca per leggere.<br>
      Trascina a 360° per guardarti intorno • WASD / Frecce per fluttuare (E/Q quota).
    </div>
    <div class="tess-compass" id="tessCompass">360° • 0° N</div>
  </div>
</div>

<header>
  <div class="brand" id="resetView">lamiacineteca</div>
  <nav>
    <button class="nav-btn" id="toggleSearch" aria-label="Cerca">
      <svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="11" cy="11" r="8"></circle>
        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
      </svg>
    </button>
    <button class="nav-btn" id="openAbout">ABOUT</button>
    <button class="nav-btn" id="toggleList">LIST</button>
  </nav>
</header>

<div class="search-bar" id="searchBar">
  <input type="text" id="searchInput" placeholder="cerca film, regista, #tag...">
  <button class="search-clear" id="clearSearch">✕</button>
</div>

<div id="genreView">
  <div class="genre-inner">
    <div class="genre-topbar">
      <div class="genre-actions-left">
        <button class="back-space-btn" id="exitGenreBtn">← Torna allo spazio</button>
        <button class="enter-tess-btn" id="openTesseractFromGrid">✦ Entra nel Tesseract 360°</button>
      </div>
      <div class="genre-pills" id="genrePills"></div>
    </div>
    <div class="genre-hero">
      <div>
        <div class="genre-kicker">Cartella Genere</div>
        <h1 id="genreTitle"></h1>
      </div>
      <div class="genre-stats" id="genreStats"></div>
    </div>
    <div class="folder-grid" id="folderGrid"></div>
  </div>
</div>

<div id="listView">
  <div class="list-inner">
    <div class="list-header">
      <span>Archivio Film</span>
      <span id="listStats"></span>
    </div>
    <div id="listRows"></div>
  </div>
</div>

<div class="backdrop" id="filmModal">
  <div class="modal">
    <button class="close-btn" id="closeFilmModal">✕</button>
    <div class="modal-top">
      <img id="mPoster" class="modal-poster" alt="">
      <div class="modal-info">
        <h2 id="mTitle"></h2>
        <div class="modal-meta" id="mMeta"></div>
        <div class="modal-tags" id="mTags"></div>
        <div class="modal-pop" id="mPop"></div>
      </div>
    </div>
    <div class="modal-review" id="mRev"></div>
  </div>
</div>

<div class="backdrop" id="aboutModal">
  <div class="modal" style="max-width:460px">
    <button class="close-btn" id="closeAboutModal">✕</button>
    <div class="modal-info">
      <h2>lamiacineteca</h2>
      <div class="modal-meta" id="aboutStats"></div>
    </div>
    <div class="modal-review" style="margin-top:14px;padding-top:14px">
      Una costellazione interattiva di film e recensioni personali. Clicca sul nome di un genere per tuffarti dentro la sua cartella (o nella libreria 3D Tesseract di Interstellar), oppure esplora le singole locandine nello spazio.
    </div>
  </div>
</div>

<script>
const FILMS = __FILMS__;
const BGS = __BGS__;
const BG_CFG = __BG_CFG__;
const TESSERACT_GENRES = __TESS_GENRES__;
const LALALAND_GENRES = __LALA_GENRES__;
const LALA_COLLINA = __COLLINA__;

function encodeAssetUrl(url) {
  if (!url || url.startsWith("data:") || url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }
  return encodeURI(url).replace(/#/g, "%23");
}

function isTesseractGenre(name) {
  const low = (name || "").trim().toLowerCase();
  return TESSERACT_GENRES.some(g => low === g || low.includes(g));
}

function isLaLaLandGenre(name) {
  const low = (name || "").trim().toLowerCase();
  return LALALAND_GENRES.some(g => low === g || low.includes(g));
}

// ============================================================================
// SFONDI GIF CON DISSOLVENZA
// ============================================================================
const bgLayers = [document.getElementById("bgA"), document.getElementById("bgB")];
let activeBgLayer = 0;

(function initBackgrounds() {
  if (!BGS || BGS.length === 0) return;
  const blurCss = BG_CFG.blur > 0 ? "blur(" + BG_CFG.blur + "px)" : "none";
  const transCss = "opacity " + BG_CFG.fade + "s ease-in-out";

  bgLayers.forEach(el => {
    el.style.filter = blurCss;
    el.style.transition = transCss;
  });

  let idx = 0;
  bgLayers[0].src = encodeAssetUrl(BGS[0]);
  bgLayers[0].style.opacity = String(BG_CFG.opacity);

  if (BGS.length > 1) {
    setInterval(() => {
      idx = (idx + 1) % BGS.length;
      const next = 1 - activeBgLayer;
      bgLayers[next].src = encodeAssetUrl(BGS[idx]);
      requestAnimationFrame(() => {
        bgLayers[next].style.opacity = String(BG_CFG.opacity);
        bgLayers[activeBgLayer].style.opacity = "0";
        activeBgLayer = next;
      });
    }, Math.max(2000, BG_CFG.duration * 1000));
  }
})();

function popcornSVG(v) {
  const bag =
    '<rect x="10" y="14.5" width="24" height="2.2" rx="1" fill="#ffffff"/>' +
    '<polygon points="11.5,17.5 16.5,17.5 18,34 14,34" fill="#ffffff"/>' +
    '<polygon points="18.2,17.5 25.8,17.5 25,34 19,34" fill="#ffffff"/>' +
    '<polygon points="27.5,17.5 32.5,17.5 30,34 26,34" fill="#ffffff"/>';

  if (v >= 8) {
    return '<svg viewBox="0 0 44 36" title="Voto: ' + v + '/10">' +
      '<circle cx="15" cy="11" r="4.2" fill="#ffffff"/>' +
      '<circle cx="22" cy="9" r="5" fill="#ffffff"/>' +
      '<circle cx="29" cy="11" r="4.2" fill="#ffffff"/>' +
      '<circle cx="18" cy="5.5" r="3.6" fill="#ffffff"/>' +
      '<circle cx="26" cy="5.8" r="3.5" fill="#ffffff"/>' +
      '<circle cx="11.5" cy="12.5" r="2.8" fill="#ffffff"/>' +
      '<circle cx="32.5" cy="12.5" r="2.8" fill="#ffffff"/>' +
      '<circle cx="7.5" cy="17.5" r="1.8" fill="#ffffff"/>' +
      '<circle cx="36.5" cy="18.5" r="1.6" fill="#ffffff"/>' +
      bag + '</svg>';
  }
  if (v >= 5) {
    return '<svg viewBox="0 0 44 36" title="Voto: ' + v + '/10">' +
      '<circle cx="15.5" cy="13.2" r="3.1" fill="#ffffff"/>' +
      '<circle cx="22" cy="12.5" r="3.6" fill="#ffffff"/>' +
      '<circle cx="28.5" cy="13.2" r="3.1" fill="#ffffff"/>' +
      bag + '</svg>';
  }
  return '<svg viewBox="0 0 44 36" title="Voto: ' + v + '/10">' +
    '<line x1="4" y1="33.5" x2="40" y2="33.5" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" opacity="0.45"/>' +
    '<g transform="translate(0,-2) rotate(82 22 23)">' + bag + '</g>' +
    '<circle cx="34.5" cy="31.5" r="1.4" fill="#ffffff" opacity="0.85"/>' +
    '</svg>';
}

// ============================================================================
// CANVAS SPAZIO 3D + WARP
// ============================================================================
const canvas = document.getElementById("space");
const ctx = canvas.getContext("2d");
const warpCanvas = document.getElementById("warpCanvas");
const wctx = warpCanvas.getContext("2d");

let W = 0, H = 0, DPR = Math.min(window.devicePixelRatio || 1, 2);

function resize() {
  W = window.innerWidth;
  H = window.innerHeight;
  canvas.width = W * DPR;
  canvas.height = H * DPR;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

  warpCanvas.width = W * DPR;
  warpCanvas.height = H * DPR;
  wctx.setTransform(DPR, 0, 0, DPR, 0, 0);

  if (tessThree.renderer && tessThree.camera) {
    tessThree.camera.aspect = W / H;
    tessThree.camera.updateProjectionMatrix();
    tessThree.renderer.setSize(W, H);
  }
}
window.addEventListener("resize", resize);

const bgStars = Array.from({ length: 240 }, () => ({
  x: (Math.random() - 0.5) * 2200,
  y: (Math.random() - 0.5) * 2200,
  z: (Math.random() - 0.5) * 2200,
  r: Math.random() * 1.2 + 0.3,
  a: Math.random() * 0.55 + 0.15,
  tw: Math.random() * Math.PI * 2
}));

const warpStreaks = Array.from({ length: 140 }, (_, i) => ({
  angle: (i / 140) * Math.PI * 2 + Math.random() * 0.15,
  distOffset: Math.random(),
  speed: 0.7 + Math.random() * 0.9,
  width: 0.8 + Math.random() * 1.8,
  gold: i % 5 === 0
}));

const genreMap = new Map();
const posterCache = new Map();

FILMS.forEach(f => {
  const g = (f.genere || "Cinema").trim();
  if (!genreMap.has(g)) genreMap.set(g, []);
  genreMap.get(g).push(f);

  if (f.poster && !posterCache.has(f.poster)) {
    const img = new Image();
    const entry = { img, loaded: false };
    img.onload = () => { entry.loaded = true; };
    img.src = encodeAssetUrl(f.poster);
    posterCache.set(f.poster, entry);
  }
});

const genres = Array.from(genreMap.keys());
const nodes = [];
const clusters = [];
const fallbackGradients = [
  ["#2c1f35", "#12101a"],
  ["#192d3d", "#0e151c"],
  ["#362719", "#16110d"],
  ["#1b3026", "#0e1713"],
  ["#321d24", "#150e11"]
];

genres.forEach((g, gi) => {
  const list = genreMap.get(g);
  const totalG = genres.length;
  const phi = Math.acos(1 - (2 * (gi + 0.5)) / Math.max(totalG, 1));
  const theta = Math.PI * (1 + Math.sqrt(5)) * gi;
  const clusterRadius = totalG === 1 ? 0 : Math.min(260, 140 + totalG * 22);

  const cx = clusterRadius * Math.sin(phi) * Math.cos(theta);
  const cy = clusterRadius * Math.cos(phi) * 0.85;
  const cz = clusterRadius * Math.sin(phi) * Math.sin(theta);

  const clusterNodes = [];

  list.forEach((film, fi) => {
    const n = list.length;
    const p2 = Math.acos(1 - (2 * (fi + 0.5)) / Math.max(n, 1));
    const t2 = Math.PI * (1 + Math.sqrt(5)) * fi + gi;
    const spread = n === 1 ? 26 : Math.min(145, 55 + n * 16);

    const cached = film.poster ? posterCache.get(film.poster) : null;

    const nodeObj = {
      film,
      genre: g,
      index: nodes.length,
      x: cx + spread * Math.sin(p2) * Math.cos(t2),
      y: cy + spread * Math.cos(p2),
      z: cz + spread * Math.sin(p2) * Math.sin(t2),
      img: cached ? cached.img : null,
      isImgLoaded: () => Boolean(cached && cached.loaded),
      grad: fallbackGradients[(gi + fi) % fallbackGradients.length],
      connections: 0,
      screenX: 0,
      screenY: 0,
      screenW: 0,
      screenH: 0,
      depth: 0,
      visible: true
    };
    nodes.push(nodeObj);
    clusterNodes.push(nodeObj);
  });

  const minNodeY = clusterNodes.length
    ? Math.min(...clusterNodes.map(nd => nd.y))
    : cy;

  clusters.push({
    name: g,
    label: g.toUpperCase(),
    count: list.length,
    nodes: clusterNodes,
    x: cx,
    y: cy,
    z: cz,
    labelY: minNodeY - 46,
    screenX: 0,
    screenY: 0,
    hitW: 0,
    hitH: 0,
    depth: 0,
    visible: false
  });
});

const edges = [];
for (let i = 0; i < nodes.length; i++) {
  for (let j = i + 1; j < nodes.length; j++) {
    const a = nodes[i].film;
    const b = nodes[j].film;
    const sameGenre = a.genere && b.genere && a.genere.toLowerCase() === b.genere.toLowerCase();
    const sameDir = a.regista && b.regista && a.regista.toLowerCase() === b.regista.toLowerCase();
    const sharedTag = (a.tag || []).some(t => (b.tag || []).map(x => x.toLowerCase()).includes(t.toLowerCase()));

    if (sameGenre || sameDir || sharedTag) {
      edges.push({ a: i, b: j, strong: sameDir || sharedTag });
      nodes[i].connections++;
      nodes[j].connections++;
    }
  }
}

if (edges.length === 0 && nodes.length > 1) {
  for (let i = 0; i < nodes.length - 1; i++) {
    edges.push({ a: i, b: i + 1, strong: false });
    nodes[i].connections++;
    nodes[i + 1].connections++;
  }
}

let rotY = 0.25;
let rotX = -0.12;
let velY = 0.0018;
let velX = 0;
let zoom = 1.0;
let isDragging = false;
let dragMoved = false;
let lastX = 0, lastY = 0;
let pinchDist = 0;
let hoveredNode = null;
let hoveredCluster = null;
let searchQuery = "";
let activeGenreFolder = null;

let activeLaLaLandGenre = null;
const lalaLit = new Set();
const lalaFilms = new Map();
let lalaTimer = null;
let lalaResizeTimer = null;
let lalaImg = null;          // immagine della collina: { ok, url, w, h }
let lalaCoordOn = false;     // modalità "coordinate" per posizionare i due attori
let lalaCoordPunti = [];

function lalaRng(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const lalaN = v => Math.round(v * 10) / 10;

const lalaHintOriginale = (document.querySelector(".lala-hint") || { innerHTML: "" }).innerHTML;
const lalaBtnCoord = (() => {
  const b = document.createElement("button");
  b.className = "tess-btn";
  b.id = "lalaCoordBtn";
  b.textContent = "Coordinate";
  b.style.display = "none";
  const dx = document.querySelector(".lala-hud-right");
  if (dx) dx.insertBefore(b, dx.firstChild);
  return b;
})();
const lalaCoordBox = (() => {
  const d = document.createElement("div");
  d.className = "lala-coord";
  d.style.display = "none";
  document.getElementById("lalalandView").appendChild(d);
  return d;
})();
lalaBtnCoord.addEventListener("click", () => {
  lalaCoordOn = !lalaCoordOn;
  lalaCoordPunti = [];
  document.querySelectorAll("#lalalandMount .lala-punto").forEach(n => n.remove());
  lalaCoordAggiorna();
});
// in modalità coordinate il clic non accende le figure: registra il punto
document.getElementById("lalalandMount").addEventListener("click", e => {
  if (!lalaCoordOn) return;
  e.stopPropagation();
  e.preventDefault();
  const svg = e.currentTarget.querySelector("svg");
  if (!svg || !lalaImg || !lalaImg.ok) return;
  const pt = svg.createSVGPoint();
  pt.x = e.clientX;
  pt.y = e.clientY;
  const p = pt.matrixTransform(svg.getScreenCTM().inverse());
  lalaCoordPunti.push([lalaN(p.x / lalaImg.w * 100), lalaN(p.y / lalaImg.h * 100)]);
  if (lalaCoordPunti.length > 6) lalaCoordPunti.shift();
  const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  c.setAttribute("cx", p.x);
  c.setAttribute("cy", p.y);
  c.setAttribute("r", lalaImg.h * 0.006);
  c.setAttribute("fill", "#ff5a7a");
  c.setAttribute("class", "lala-punto");
  svg.appendChild(c);
  lalaCoordAggiorna();
}, true);

function lalaEsc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// linea morbida che passa vicino a tutti i punti
function lalaCurva(punti) {
  let d = "M" + lalaN(punti[0][0]) + " " + lalaN(punti[0][1]);
  for (let i = 1; i < punti.length - 1; i++) {
    const mx = (punti[i][0] + punti[i + 1][0]) / 2;
    const my = (punti[i][1] + punti[i + 1][1]) / 2;
    d += " Q" + lalaN(punti[i][0]) + " " + lalaN(punti[i][1]) + " " + lalaN(mx) + " " + lalaN(my);
  }
  const u = punti[punti.length - 1];
  return d + " L" + lalaN(u[0]) + " " + lalaN(u[1]);
}

// Mia e Sebastian che ballano (origine ai piedi, y negativa verso l'alto)
function lalaMarkupCoppia() {
  return '' +
    '<circle class="s" cx="-30" cy="-118" r="10.5"/>' +
    '<path class="s" d="M-43 -105 L-17 -105 L-21 -56 L-39 -56 Z"/>' +
    '<path class="l" stroke-width="11" d="M-33 -58 L-38 -2"/>' +
    '<path class="l" stroke-width="11" d="M-27 -58 L-12 -34 L-6 -6"/>' +
    '<path class="l" stroke-width="8" d="M-41 -100 L-58 -80 L-64 -58"/>' +
    '<path class="l" stroke-width="8" d="M-20 -100 L-2 -92 L14 -96"/>' +
    '<circle class="s" cx="31" cy="-119" r="10"/>' +
    '<ellipse class="s" cx="40" cy="-121" rx="6" ry="8"/>' +
    '<path class="s" d="M23 -107 L38 -107 L36 -78 L25 -78 Z"/>' +
    '<path class="s" d="M25 -79 L36 -79 C54 -60 68 -28 74 -6 C42 -16 8 -16 -4 -6 C0 -28 12 -60 25 -79 Z"/>' +
    '<path class="l" stroke-width="7" d="M26 -12 L24 0"/>' +
    '<path class="l" stroke-width="7" d="M44 -12 L50 -2"/>' +
    '<path class="l" stroke-width="7" d="M25 -102 L18 -98 L14 -96"/>' +
    '<path class="l" stroke-width="7" d="M37 -103 L58 -114 L70 -130"/>';
}

// figure singole in pose da musical
function lalaMarkupSingola(tipo) {
  if (tipo === "gonna") {
    return '<g transform="translate(-31 0)">' +
      '<circle class="s" cx="31" cy="-119" r="10"/>' +
      '<ellipse class="s" cx="39" cy="-121" rx="6" ry="8"/>' +
      '<path class="s" d="M23 -107 L38 -107 L36 -78 L25 -78 Z"/>' +
      '<path class="s" d="M25 -79 L36 -79 C54 -60 68 -28 74 -6 C42 -16 8 -16 -4 -6 C0 -28 12 -60 25 -79 Z"/>' +
      '<path class="l" stroke-width="7" d="M26 -12 L24 0"/>' +
      '<path class="l" stroke-width="7" d="M44 -12 L50 -2"/>' +
      '<path class="l" stroke-width="7" d="M24 -103 L6 -112 L-8 -126"/>' +
      '<path class="l" stroke-width="7" d="M37 -103 L58 -114 L70 -130"/>' +
      '</g>';
  }
  if (tipo === "ombrello") {
    return '' +
      '<circle class="s" cx="0" cy="-118" r="10.5"/>' +
      '<path class="s" d="M-13 -105 L13 -105 L9 -56 L-9 -56 Z"/>' +
      '<path class="l" stroke-width="11" d="M-4 -58 L-20 -4"/>' +
      '<path class="l" stroke-width="11" d="M5 -58 L8 -30 L24 -4"/>' +
      '<path class="l" stroke-width="8" d="M13 -100 L34 -110 L38 -124"/>' +
      '<path class="l" stroke-width="8" d="M-13 -100 L-30 -80 L-26 -62"/>' +
      '<path class="l" stroke-width="3" d="M38 -124 L38 -156"/>' +
      '<path class="s" d="M8 -154 Q38 -188 68 -154 Q53 -160 38 -154 Q23 -160 8 -154 Z"/>';
  }
  return '' +
    '<circle class="s" cx="0" cy="-118" r="10.5"/>' +
    '<path class="s" d="M-13 -105 L13 -105 L9 -56 L-9 -56 Z"/>' +
    '<path class="l" stroke-width="11" d="M-4 -58 L-14 -2"/>' +
    '<path class="l" stroke-width="11" d="M5 -58 L18 -32 L26 -5"/>' +
    '<path class="l" stroke-width="8" d="M13 -100 L32 -120 L42 -142"/>' +
    '<path class="l" stroke-width="8" d="M-13 -100 L-32 -84 L-38 -62"/>';
}

function lalaFiguraSVG(film, interno, x, y, scala, largo, fontSize, extra, maxCar) {
  let titolo = film.titolo || "";
  const lim = maxCar || 28;
  if (titolo.length > lim) titolo = titolo.slice(0, lim - 1) + "…";
  const nomeAria = lalaEsc((film.titolo || "Film") + (film.regista ? ", di " + film.regista : ""));
  const acceso = lalaLit.has(film.id) ? " acceso" : "";
  return '<g class="fig' + (extra || "") + acceso + '" data-id="' + lalaEsc(film.id) + '" role="button" tabindex="0"' +
    ' aria-label="' + nomeAria + '" transform="translate(' + lalaN(x) + ' ' + lalaN(y) + ') scale(' + lalaN(scala * 100) / 100 + ')">' +
    '<ellipse class="alone" cx="0" cy="-66" rx="' + largo + '" ry="120" fill="url(#lala-alone)"/>' +
    '<rect x="' + (-largo) + '" y="-166" width="' + (largo * 2) + '" height="180" fill="transparent"/>' +
    '<g class="respiro">' + interno + '</g>' +
    '<text class="et" x="0" y="40" font-size="' + fontSize + '">' + lalaEsc(titolo) + '</text>' +
    '</g>';
}

function lalaLampione(x, y, b) {
  return '<g transform="translate(' + lalaN(x) + ' ' + lalaN(y) + ') scale(' + b + ')">' +
    '<ellipse cx="0" cy="2" rx="150" ry="20" fill="url(#lala-alone-suolo)"/>' +
    '<circle class="lampada" cx="0" cy="-268" r="150" fill="url(#lala-lampada)"/>' +
    '<path d="M-5 0 L-3.5 -246 L3.5 -246 L5 0 Z" fill="#050210"/>' +
    '<path d="M-15 -248 L15 -248 L11 -266 L-11 -266 Z" fill="#050210"/>' +
    '<path d="M-13 -266 L0 -288 L13 -266 Z" fill="#050210"/>' +
    '<rect x="-8" y="-266" width="16" height="18" fill="#ffe2a8"/>' +
    '</g>';
}

function lalaPosti(n, W, H, portrait, cresta) {
  const hh = H - cresta;
  const out = [];
  if (!portrait) {
    const xs = [0.22, 0.78, 0.08, 0.92, 0.31, 0.69, 0.15, 0.85];
    for (let i = 0; i < n; i++) {
      const giro = Math.floor(i / xs.length);
      out.push({ x: W * xs[i % xs.length], y: cresta + hh * (0.2 + 0.16 * (i % 2) + 0.3 * giro), s: 1 });
    }
  } else {
    // file distanziate: più lontane (in alto) più piccole, più vicine più grandi
    const righe = [
      { dy: 0.08, s: 0.85 },
      { dy: 0.36, s: 0.95 },
      { dy: 0.64, s: 1.05 }
    ];
    const esterni = [0.16, 0.84];
    const interni = [0.37, 0.63];
    for (let i = 0; i < n; i++) {
      const r = righe[Math.floor(i / 2) % righe.length];
      const giro = Math.floor(i / 6);
      const xs = giro % 2 === 0 ? esterni : interni;
      out.push({ x: W * xs[i % 2], y: cresta + hh * r.dy, s: r.s });
    }
  }
  return out;
}

function lalaScenaSVG(lista, W, H) {
  const portrait = H > W;
  const b = portrait ? 1.3 : 1;
  const orizzonte = Math.round(H * (portrait ? 0.40 : 0.62));
  const cresta = Math.round(H * (portrait ? 0.52 : 0.78));
  const hh = H - cresta;
  const f = orizzonte / H;
  const rnd = lalaRng(20161209);
  let s = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="xMidYMid slice" role="group" aria-label="Collina di La La Land al tramonto">';

  s += '<defs>' +
    '<linearGradient id="lala-cielo" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0" stop-color="#120a2e"/>' +
      '<stop offset="' + (f * 0.5).toFixed(3) + '" stop-color="#2b1654"/>' +
      '<stop offset="' + (f * 0.8).toFixed(3) + '" stop-color="#8a3a78"/>' +
      '<stop offset="' + (f * 0.96).toFixed(3) + '" stop-color="#e8806c"/>' +
      '<stop offset="' + f.toFixed(3) + '" stop-color="#ffc27a"/>' +
    '</linearGradient>' +
    '<linearGradient id="lala-valle" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d1658"/><stop offset="1" stop-color="#120a22"/></linearGradient>' +
    '<linearGradient id="lala-colle" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d1858"/><stop offset="1" stop-color="#0e0720"/></linearGradient>' +
    '<radialGradient id="lala-foschia"><stop offset="0" stop-color="#ffb36b" stop-opacity="0.6"/><stop offset="1" stop-color="#ffb36b" stop-opacity="0"/></radialGradient>' +
    '<radialGradient id="lala-alone"><stop offset="0" stop-color="#ffd9a0" stop-opacity="0.85"/><stop offset="0.55" stop-color="#ff9eb5" stop-opacity="0.28"/><stop offset="1" stop-color="#ff9eb5" stop-opacity="0"/></radialGradient>' +
    '<radialGradient id="lala-lampada"><stop offset="0" stop-color="#ffe2a8" stop-opacity="0.75"/><stop offset="1" stop-color="#ffe2a8" stop-opacity="0"/></radialGradient>' +
    '<radialGradient id="lala-alone-suolo"><stop offset="0" stop-color="#ffd58a" stop-opacity="0.38"/><stop offset="1" stop-color="#ffd58a" stop-opacity="0"/></radialGradient>' +
    '</defs>';

  s += '<rect width="' + W + '" height="' + H + '" fill="url(#lala-cielo)"/>';

  for (let i = 0; i < 70; i++) {
    const x = rnd() * W, y = rnd() * orizzonte * 0.72, r = 0.5 + rnd() * 1.3;
    s += '<circle class="stella" cx="' + lalaN(x) + '" cy="' + lalaN(y) + '" r="' + lalaN(r) + '" fill="#fff4e0" style="animation-delay:' + (rnd() * 6).toFixed(1) + 's;animation-duration:' + (3 + rnd() * 4).toFixed(1) + 's"/>';
  }

  s += '<ellipse cx="' + (W / 2) + '" cy="' + orizzonte + '" rx="' + Math.round(W * 0.75) + '" ry="' + Math.round(H * 0.16) + '" fill="url(#lala-foschia)"/>';

  // colline lontane
  const nPunti = Math.ceil(W / 80) + 1;
  const lontane = [];
  for (let i = 0; i < nPunti; i++) {
    lontane.push([i * W / (nPunti - 1), orizzonte - 16 + Math.sin(i * 0.8) * 14 + (rnd() - 0.5) * 24]);
  }
  s += '<path d="' + lalaCurva(lontane) + ' L' + W + ' ' + H + ' L0 ' + H + ' Z" fill="url(#lala-valle)"/>';

  // luci della città
  const colori = ["#ffd58a", "#fff1c9", "#ff9eb5", "#ffb36b", "#ffe9a8"];
  const nLuci = Math.round(W / 5);
  for (let i = 0; i < nLuci; i++) {
    const x = rnd() * W;
    const y = orizzonte + 4 + Math.pow(rnd(), 1.5) * (cresta - orizzonte - 6);
    const r = 0.7 + rnd() * 1.5;
    const col = colori[Math.floor(rnd() * colori.length)];
    const tw = rnd() < 0.25;
    s += '<circle class="luce' + (tw ? ' tw' : '') + '" cx="' + lalaN(x) + '" cy="' + lalaN(y) + '" r="' + lalaN(r) + '" fill="' + col + '" opacity="' + (0.4 + rnd() * 0.6).toFixed(2) + '"' +
      (tw ? ' style="animation-delay:' + (rnd() * 5).toFixed(1) + 's"' : '') + '/>';
  }

  // collina in primo piano
  const crestaPunti = [[0, cresta + 30], [W * 0.18, cresta + 6], [W * 0.4, cresta - 8], [W * 0.62, cresta - 4], [W * 0.84, cresta + 10], [W, cresta + 26]];
  const dCresta = lalaCurva(crestaPunti);
  s += '<path d="' + dCresta + ' L' + W + ' ' + H + ' L0 ' + H + ' Z" fill="url(#lala-colle)"/>';
  s += '<path d="' + dCresta + '" fill="none" stroke="#5a3590" stroke-width="2.5" opacity="0.6"/>';

  // figure
  const films = lista.slice();
  const iCoppia = Math.max(0, films.findIndex(x => /la\s*la\s*land/i.test(x.titolo || "")));
  const filmCoppia = films.length ? films.splice(iCoppia, 1)[0] : null;
  const posti = lalaPosti(films.length, W, H, portrait, cresta);
  const tipi = ["gonna", "uomo", "ombrello"];
  const fsFont = portrait ? 22 : 15;
  const maxCar = portrait ? 16 : 28;
  const elementi = [];

  if (filmCoppia) {
    const yC = cresta + hh * (portrait ? 0.22 : 0.4);
    elementi.push({ y: yC, svg: lalaFiguraSVG(filmCoppia, lalaMarkupCoppia(), W / 2, yC, 1.65 * b, 110, fsFont * 0.9, " coppia", maxCar) });
    s += lalaLampione(W / 2 - 215 * b, yC + 6, b);
    s += lalaLampione(W / 2 + 215 * b, yC + 6, b);
  }
  films.forEach((film, i) => {
    const p = posti[i];
    elementi.push({ y: p.y, svg: lalaFiguraSVG(film, lalaMarkupSingola(tipi[i % tipi.length]), p.x, p.y, 1.2 * b * p.s, 80, fsFont, "", maxCar) });
  });
  elementi.sort((a, c) => a.y - c.y);
  elementi.forEach(e => { s += e.svg; });

  return s + '</svg>';
}

function lalaCaricaImmagine(dopo) {
  if (lalaImg) { dopo(); return; }
  const url = LALA_COLLINA.img.split("/").map(encodeURIComponent).join("/");
  const im = new Image();
  im.onload = () => { lalaImg = { ok: true, url, w: im.naturalWidth, h: im.naturalHeight }; dopo(); };
  im.onerror = () => { lalaImg = { ok: false }; dopo(); };
  im.src = url;
}

function lalaStellaPath(cx, cy, R) {
  let d = "";
  for (let i = 0; i < 10; i++) {
    const ang = -Math.PI / 2 + (i * Math.PI) / 5;
    const r = i % 2 ? R * 0.42 : R;
    d += (i ? "L" : "M") + lalaN(cx + Math.cos(ang) * r) + " " + lalaN(cy + Math.sin(ang) * r);
  }
  return d + "Z";
}

// la foto della collina con, nel cielo, una stella per ogni film del genere
function lalaScenaImmagine(lista, ar) {
  const nw = lalaImg.w, nh = lalaImg.h, url = lalaImg.url;
  const c = LALA_COLLINA.cielo;
  const u = nh / 1080;

  // parte della foto che si vede (al centro, anche su schermi stretti)
  let vw = nw, vh = nh;
  if (ar < nw / nh) vw = nh * ar; else vh = nw / ar;
  const x0 = (nw - vw) / 2, y0 = (nh - vh) / 2;

  // zona del cielo dove stanno le stelle, limitata a quello che si vede
  const sx1 = Math.max((c[0] / 100) * nw, x0 + vw * 0.05), sx2 = Math.min((c[2] / 100) * nw, x0 + vw * 0.95);
  const sy1 = Math.max((c[1] / 100) * nh, y0 + vh * (ar < 1 ? 0.27 : 0.18)), sy2 = Math.min((c[3] / 100) * nh, y0 + vh * 0.6);
  const bw = Math.max(40, sx2 - sx1), bh = Math.max(40, sy2 - sy1);

  const rnd = lalaRng(20161209);
  const buio = (LALA_COLLINA.buio == null) ? 0.2 : LALA_COLLINA.buio;
  let s = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + lalaN(x0) + ' ' + lalaN(y0) + ' ' + lalaN(vw) + ' ' + lalaN(vh) + '" preserveAspectRatio="xMidYMid slice" role="group" aria-label="Collina di La La Land con le stelle dei film">';
  s += '<defs><radialGradient id="lala-alone"><stop offset="0" stop-color="#ffd9a0" stop-opacity="0.9"/><stop offset="0.45" stop-color="#ffb36b" stop-opacity="0.3"/><stop offset="1" stop-color="#ffb36b" stop-opacity="0"/></radialGradient></defs>';
  s += '<image href="' + url + '" x="0" y="0" width="' + nw + '" height="' + nh + '" preserveAspectRatio="none"/>';
  s += '<rect width="' + nw + '" height="' + nh + '" fill="#0a0414" opacity="' + buio.toFixed(2) + '"/>';

  // piccole stelle di sfondo (non cliccabili)
  for (let i = 0; i < 46; i++) {
    const x = sx1 + rnd() * bw, y = sy1 + rnd() * bh * 1.15, r = (0.7 + rnd() * 1.5) * u;
    s += '<circle class="stella" cx="' + lalaN(x) + '" cy="' + lalaN(y) + '" r="' + lalaN(r) + '" fill="#fff4e0" style="animation-delay:' + (rnd() * 6).toFixed(1) + 's;animation-duration:' + (3 + rnd() * 4).toFixed(1) + 's"/>';
  }

  // una stella per ogni film, sparse nel cielo
  const n = lista.length;
  const cols = Math.max(1, Math.round(Math.sqrt(n * bw / bh)));
  const righe = Math.ceil(n / cols);
  const cw = bw / cols, ch = bh / righe;
  const Rbase = (ar < 1 ? 15 : 19) * u;
  lista.forEach((film, i) => {
    let h = 0;
    for (const k of String(film.id)) h = (h * 31 + k.charCodeAt(0)) >>> 0;
    const t1 = (h % 1000) / 1000, t2 = ((h >>> 10) % 1000) / 1000;
    const R = Rbase * (0.55 + t1 * 0.9);            // dimensioni diverse, sempre le stesse per ogni film
    const durata = (4 + t2 * 3).toFixed(1);         // ogni stella pulsa con il suo ritmo
    const ritardo = (t1 * -6).toFixed(1);
    const col = i % cols, riga = Math.floor(i / cols);
    const sfasa = (riga % 2) ? cw * 0.25 : 0;
    const cx = Math.min(sx2, sx1 + cw * (col + 0.5) + sfasa + (rnd() - 0.5) * cw * 0.4);
    const cy = sy1 + ch * (riga + 0.5) + (rnd() - 0.5) * ch * 0.4;
    let titolo = film.titolo || "";
    if (titolo.length > 26) titolo = titolo.slice(0, 25) + "…";
    const nomeAria = lalaEsc((film.titolo || "Film") + (film.regista ? ", di " + film.regista : ""));
    s += '<g class="fig stella-film' + (lalaLit.has(film.id) ? ' acceso' : '') + '" data-id="' + lalaEsc(film.id) + '" role="button" tabindex="0" aria-label="' + nomeAria + '">' +
      '<g class="pulsa" style="animation-duration:' + durata + 's;animation-delay:' + ritardo + 's">' +
        '<circle class="alone" cx="' + lalaN(cx) + '" cy="' + lalaN(cy) + '" r="' + lalaN(R * 3.4) + '" fill="url(#lala-alone)"/>' +
        '<path class="corpo" d="' + lalaStellaPath(cx, cy, R) + '"/>' +
      '</g>' +
      '<circle cx="' + lalaN(cx) + '" cy="' + lalaN(cy) + '" r="' + lalaN(Math.max(R * 2.2, 36 * u)) + '" fill="transparent"/>' +
      '<text class="et" x="' + lalaN(cx) + '" y="' + lalaN(cy + R * 1.6 + 26 * u) + '" font-size="' + lalaN(26 * u) + '">' + lalaEsc(titolo) + '</text>' +
      '</g>';
  });
  return s + '</svg>';
}

function lalaImpostaHud(conImmagine, nFilm) {
  const hint = document.querySelector(".lala-hint");
  if (hint) {
    if (conImmagine) {
      hint.innerHTML = "Le stelle nel cielo sono i tuoi film musical.<br>Clicca (o tocca) una stella per leggere la recensione." +
        (LALA_COLLINA.impostate ? "" : "<br>Zona del cielo di prova: usa il pulsante Coordinate per sistemarla.");
    } else {
      hint.innerHTML = lalaHintOriginale;
    }
  }
  lalaBtnCoord.style.display = conImmagine ? "" : "none";
  if (!conImmagine) { lalaCoordOn = false; lalaCoordBox.style.display = "none"; }
}

function lalaDisegna() {
  if (!activeLaLaLandGenre) return;
  const mount = document.getElementById("lalalandMount");
  const lista = genreMap.get(activeLaLaLandGenre) || [];
  lalaFilms.clear();
  lista.forEach(f => lalaFilms.set(f.id, f));
  const ar = window.innerWidth / Math.max(1, window.innerHeight);

  if (LALA_COLLINA && LALA_COLLINA.img && !lalaImg) {
    mount.innerHTML = "";
    lalaCaricaImmagine(() => lalaDisegna());
    return;
  }
  if (LALA_COLLINA && lalaImg && lalaImg.ok && lista.length) {
    mount.innerHTML = lalaScenaImmagine(lista, ar);
    lalaImpostaHud(true, lista.length);
    lalaCoordAggiorna();
    return;
  }
  let Wv, Hv;
  if (ar >= 1) { Hv = 900; Wv = Math.round(900 * Math.min(ar, 3)); }
  else { Wv = 900; Hv = Math.round(900 / Math.max(ar, 0.3)); }
  mount.innerHTML = lalaScenaSVG(lista, Wv, Hv);
  lalaImpostaHud(false, lista.length);
}

// strumento per trovare le coordinate dei due attori nell'immagine
function lalaCoordAggiorna() {
  if (!lalaCoordOn) { lalaCoordBox.style.display = "none"; return; }
  let t = "Coordinate: clicca l'angolo in alto a sinistra e poi quello in basso a destra della zona di cielo dove vuoi le stelle.<br>" +
    "Scrivile in film/collina.txt su una riga, per esempio: cielo: 6.0, 4.0, 94.0, 36.0<br>";
  lalaCoordPunti.forEach((p, i) => { t += (i + 1) + ") x " + p[0] + "  y " + p[1] + "<br>"; });
  lalaCoordBox.innerHTML = t;
  lalaCoordBox.style.display = "block";
}

function lalaClick(g) {
  const film = lalaFilms.get(g.dataset.id);
  if (!film) return;
  const chiave = g.dataset.chiave || film.id;
  const giaAcceso = g.classList.contains("acceso");
  g.classList.add("acceso");
  lalaLit.add(chiave);
  clearTimeout(lalaTimer);
  lalaTimer = setTimeout(() => {
    if (activeLaLaLandGenre) openFilmModal(film);
  }, giaAcceso ? 0 : 650);
}

function openLaLaLand360(genreName) {
  activeLaLaLandGenre = genreName;
  activeTesseractGenre = null;
  activeGenreFolder = null;
  document.getElementById("genreView").classList.remove("open", "visible");
  document.getElementById("tesseractView").classList.remove("open", "visible");
  document.getElementById("tessHoverPill").classList.remove("show");
  const hintTxt = document.getElementById("hintText");
  if (hintTxt) hintTxt.style.opacity = "0";
  document.getElementById("lalaGenreLabel").textContent = "LA LA LAND • " + genreName.toUpperCase();

  lalaLit.clear();
  lalaDisegna();

  const lv = document.getElementById("lalalandView");
  lv.classList.add("open");
  requestAnimationFrame(() => {
    lv.classList.add("visible");
  });
}

function exitLaLaLand360() {
  if (warpState) return;
  const lv = document.getElementById("lalalandView");
  lv.classList.remove("visible");
  setTimeout(() => {
    lv.classList.remove("open");
  }, 280);

  clearTimeout(lalaTimer);
  activeLaLaLandGenre = null;
  lalaCoordOn = false;
  lalaCoordBox.style.display = "none";
  const hintTxt = document.getElementById("hintText");
  if (hintTxt) hintTxt.style.opacity = "1";

  warpState = {
    mode: "out",
    genreName: "",
    startTime: performance.now(),
    duration: 620,
    startRotY: rotY,
    startRotX: rotX,
    diffY: 0,
    targetRotX: rotX,
    startZoom: 3.4,
    startVpX: W / 2,
    startVpY: H / 2
  };
}

// la scena è fatta di SVG e animazioni CSS: il ciclo di rendering non deve disegnare nulla
function renderLaLaLandLoop() {}

// ============================================================================
// MOTORE THREE.JS — LIBRERIA TESSERACT 5D (INTERSTELLAR) A 360 GRADI
// ============================================================================
let activeTesseractGenre = null;
let tessYaw = 0;
let tessPitch = 0.04;
let tessVelYaw = 0.0005;
let tessVelPitch = 0;
let tessFov = 68;
let tessCamPos = { x: 0, y: 0.4, z: 0 };
let tessDragging = false;
let tessDragMoved = false;
let tessLastX = 0, tessLastY = 0;
let tessPinchDist = 0;
const keysPressed = Object.create(null);

const tessThree = {
  initialized: false,
  renderer: null,
  scene: null,
  camera: null,
  raycaster: null,
  pointerNDC: null,
  bookGroup: null,
  filmBooks: [],
  hitTargets: [],
  hoveredBook: null,
  dustPoints: null,
  stringsMesh: null,
  amberLights: []
};

function createPosterCanvasTexture(film, gradPair) {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 768;
  const gctx = c.getContext("2d");

  const bg = gctx.createLinearGradient(0, 0, 512, 768);
  bg.addColorStop(0, gradPair[0]);
  bg.addColorStop(1, gradPair[1]);
  gctx.fillStyle = bg;
  gctx.fillRect(0, 0, 512, 768);

  gctx.strokeStyle = "rgba(255, 200, 105, 0.42)";
  gctx.lineWidth = 4;
  gctx.strokeRect(22, 22, 468, 724);

  gctx.fillStyle = "#fff5e4";
  gctx.textAlign = "center";
  gctx.font = "700 40px Georgia, serif";
  const words = (film.titolo || "FILM").toUpperCase().split(" ");
  let line = "";
  let ty = 290;
  for (let i = 0; i < words.length; i++) {
    const test = line ? line + " " + words[i] : words[i];
    if (gctx.measureText(test).width > 420 && line) {
      gctx.fillText(line, 256, ty);
      line = words[i];
      ty += 48;
    } else {
      line = test;
    }
  }
  if (line) gctx.fillText(line, 256, ty);

  gctx.fillStyle = "rgba(255, 205, 120, 0.88)";
  gctx.font = "500 22px ui-monospace, monospace";
  const sub = (film.regista || "") + (film.anno ? " • " + film.anno : "");
  gctx.fillText(sub.slice(0, 34), 256, ty + 64);

  const tex = new THREE.CanvasTexture(c);
  if ("colorSpace" in tex && THREE.SRGBColorSpace) {
    tex.colorSpace = THREE.SRGBColorSpace;
  }

  if (film.poster) {
    const img = new Image();
    if (film.poster.startsWith("http://") || film.poster.startsWith("https://")) {
      img.crossOrigin = "anonymous";
    }
    img.onload = () => {
      const iw = img.naturalWidth || 2;
      const ih = img.naturalHeight || 3;
      const targetRatio = 512 / 768;
      const imgRatio = iw / ih;
      let sx = 0, sy = 0, sw = iw, sh = ih;
      if (imgRatio > targetRatio) {
        sw = ih * targetRatio;
        sx = (iw - sw) / 2;
      } else {
        sh = iw / targetRatio;
        sy = (ih - sh) / 2;
      }
      gctx.clearRect(0, 0, 512, 768);
      gctx.drawImage(img, sx, sy, sw, sh, 0, 0, 512, 768);
      tex.needsUpdate = true;
    };
    img.src = encodeAssetUrl(film.poster);
  }

  return tex;
}

function createBookSpineTexture(film) {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 640;
  const gctx = c.getContext("2d");

  const grad = gctx.createLinearGradient(0, 0, 128, 0);
  grad.addColorStop(0, "#241409");
  grad.addColorStop(0.5, "#4a2c14");
  grad.addColorStop(1, "#241409");
  gctx.fillStyle = grad;
  gctx.fillRect(0, 0, 128, 640);

  gctx.fillStyle = "#e6b85c";
  gctx.fillRect(10, 36, 108, 6);
  gctx.fillRect(10, 52, 108, 3);
  gctx.fillRect(10, 584, 108, 3);
  gctx.fillRect(10, 596, 108, 6);

  gctx.save();
  gctx.translate(64, 320);
  gctx.rotate(-Math.PI / 2);
  gctx.fillStyle = "#ffe6b3";
  gctx.font = "700 28px Georgia, serif";
  gctx.textAlign = "center";
  gctx.textBaseline = "middle";
  const label = (film.titolo || "LIBRO").toUpperCase().slice(0, 26);
  gctx.fillText(label, 0, 0);
  gctx.restore();

  const tex = new THREE.CanvasTexture(c);
  if ("colorSpace" in tex && THREE.SRGBColorSpace) {
    tex.colorSpace = THREE.SRGBColorSpace;
  }
  return tex;
}

function createSoftGlowSprite() {
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 64;
  const gctx = c.getContext("2d");
  const grad = gctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  grad.addColorStop(0, "rgba(255, 238, 195, 1)");
  grad.addColorStop(0.35, "rgba(255, 185, 75, 0.55)");
  grad.addColorStop(1, "rgba(255, 160, 40, 0)");
  gctx.fillStyle = grad;
  gctx.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

function initThreeTesseract() {
  if (tessThree.initialized || typeof THREE === "undefined") return;
  const mount = document.getElementById("tesseractMount");

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(W, H);
  if ("outputColorSpace" in renderer && THREE.SRGBColorSpace) {
    renderer.outputColorSpace = THREE.SRGBColorSpace;
  }
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  mount.innerHTML = "";
  mount.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x060402);
  scene.fog = new THREE.FogExp2(0x080503, 0.020);

  const camera = new THREE.PerspectiveCamera(tessFov, W / H, 0.1, 160);
  camera.rotation.order = "YXZ";

  const hemiLight = new THREE.HemisphereLight(0xffd494, 0x182034, 0.85);
  scene.add(hemiLight);

  const centerLight = new THREE.PointLight(0xffb852, 3.6, 52, 1.3);
  centerLight.position.set(0, 1.5, 0);
  scene.add(centerLight);

  const lightPositions = [
    [-9.5, 5, -9.5], [9.5, 5, -9.5], [-9.5, 5, 9.5], [9.5, 5, 9.5],
    [-9.5, -5, -9.5], [9.5, -5, 9.5], [0, 13, 0], [0, -13, 0]
  ];
  lightPositions.forEach((lp, idx) => {
    const pl = new THREE.PointLight(idx % 2 === 0 ? 0xffa43c : 0xffd58a, 2.6, 40, 1.5);
    pl.position.set(lp[0], lp[1], lp[2]);
    scene.add(pl);
    tessThree.amberLights.push({ light: pl, base: 2.6, phase: idx * 0.8 });
  });

  const archGroup = new THREE.Group();
  scene.add(archGroup);

  const woodMat = new THREE.MeshStandardMaterial({
    color: 0x2b1b0f,
    roughness: 0.74,
    metalness: 0.14
  });
  const darkBeamMat = new THREE.MeshStandardMaterial({
    color: 0x150e08,
    roughness: 0.82,
    metalness: 0.22
  });
  const amberSlitMat = new THREE.MeshBasicMaterial({
    color: 0xffbe55
  });
  const amberBeamHaloMat = new THREE.MeshBasicMaterial({
    color: 0xff9f2e,
    transparent: true,
    opacity: 0.18,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide
  });

  const extent = 54;
  const gridCoords = [-19, -9.5, 9.5, 19];
  const shelfHeights = [-21.6, -16.8, -12.0, -7.2, -2.4, 2.4, 7.2, 12.0, 16.8, 21.6];

  const vPillarGeo = new THREE.BoxGeometry(0.42, extent * 2, 0.42);
  const vSlitGeo = new THREE.BoxGeometry(0.18, extent * 2, 0.18);
  const vHaloGeo = new THREE.PlaneGeometry(2.5, extent * 2);
  const shelfBoardGeo = new THREE.BoxGeometry(3.6, 0.18, 3.6);

  const bookTransforms = [];
  const bookColors = [];
  const palette = [
    new THREE.Color(0x3a2416),
    new THREE.Color(0x4d2f1b),
    new THREE.Color(0x281c14),
    new THREE.Color(0x5c3a21),
    new THREE.Color(0x1f242d),
    new THREE.Color(0x6e4726)
  ];
  const dummy = new THREE.Object3D();

  gridCoords.forEach((gx, ix) => {
    gridCoords.forEach((gz, iz) => {
      const isInner = Math.abs(gx) <= 10 && Math.abs(gz) <= 10;

      const offsets = [[-1.65, -1.65], [1.65, -1.65], [-1.65, 1.65], [1.65, 1.65]];
      offsets.forEach(([ox, oz]) => {
        const post = new THREE.Mesh(vPillarGeo, darkBeamMat);
        post.position.set(gx + ox, 0, gz + oz);
        archGroup.add(post);
      });

      const slit = new THREE.Mesh(vSlitGeo, amberSlitMat);
      slit.position.set(gx, 0, gz);
      archGroup.add(slit);

      if (isInner) {
        const halo1 = new THREE.Mesh(vHaloGeo, amberBeamHaloMat);
        halo1.position.set(gx, 0, gz);
        halo1.rotation.y = Math.PI / 4;
        archGroup.add(halo1);

        const halo2 = new THREE.Mesh(vHaloGeo, amberBeamHaloMat);
        halo2.position.set(gx, 0, gz);
        halo2.rotation.y = -Math.PI / 4;
        archGroup.add(halo2);
      }

      shelfHeights.forEach((sy, iy) => {
        const board = new THREE.Mesh(shelfBoardGeo, woodMat);
        board.position.set(gx, sy, gz);
        archGroup.add(board);

        if (isInner && Math.abs(sy) <= 18) {
          for (let side = 0; side < 4; side++) {
            const angle = (side * Math.PI) / 2;
            const cosA = Math.cos(angle);
            const sinA = Math.sin(angle);

            for (let b = -5; b <= 5; b++) {
              if (Math.abs(sy - (-2.4)) < 0.2 && Math.abs(b) <= 2) continue;

              const seed = Math.abs(ix * 31 + iz * 17 + iy * 13 + side * 7 + b);
              if (seed % 7 === 0) continue;
              const bh = 0.82 + (seed % 5) * 0.14;
              const bw = 0.18 + (seed % 3) * 0.04;
              const bd = 0.62;
              const localX = b * 0.26;
              const localZ = 1.32;

              dummy.position.set(
                gx + localX * cosA - localZ * sinA,
                sy + 0.09 + bh / 2,
                gz + localX * sinA + localZ * cosA
              );
              dummy.rotation.set(0, -angle, (seed % 5 === 0 ? 0.05 : 0));
              dummy.scale.set(bw, bh, bd);
              dummy.updateMatrix();
              bookTransforms.push(dummy.matrix.clone());
              bookColors.push(palette[seed % palette.length]);
            }
          }
        }
      });
    });
  });

  const hBeamXGeo = new THREE.BoxGeometry(extent * 2, 0.34, 0.34);
  const hSlitXGeo = new THREE.BoxGeometry(extent * 2, 0.12, 0.12);
  const hBeamZGeo = new THREE.BoxGeometry(0.34, 0.34, extent * 2);
  const hSlitZGeo = new THREE.BoxGeometry(0.12, 0.12, extent * 2);

  gridCoords.forEach(coordA => {
    [-16.8, -7.2, 2.4, 12.0].forEach(coordB => {
      const bx1 = new THREE.Mesh(hBeamXGeo, darkBeamMat);
      bx1.position.set(0, coordB + 1.4, coordA);
      archGroup.add(bx1);

      const bx2 = new THREE.Mesh(hBeamXGeo, darkBeamMat);
      bx2.position.set(0, coordB - 1.4, coordA);
      archGroup.add(bx2);

      const sx = new THREE.Mesh(hSlitXGeo, amberSlitMat);
      sx.position.set(0, coordB, coordA);
      archGroup.add(sx);

      const bz1 = new THREE.Mesh(hBeamZGeo, darkBeamMat);
      bz1.position.set(coordA, coordB + 1.4, 0);
      archGroup.add(bz1);

      const bz2 = new THREE.Mesh(hBeamZGeo, darkBeamMat);
      bz2.position.set(coordA, coordB - 1.4, 0);
      archGroup.add(bz2);

      const sz = new THREE.Mesh(hSlitZGeo, amberSlitMat);
      sz.position.set(coordA, coordB, 0);
      archGroup.add(sz);
    });
  });

  if (bookTransforms.length > 0) {
    const unitBookGeo = new THREE.BoxGeometry(1, 1, 1);
    const bookMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.72,
      metalness: 0.12
    });
    const instBooks = new THREE.InstancedMesh(unitBookGeo, bookMat, bookTransforms.length);
    bookTransforms.forEach((mat, idx) => {
      instBooks.setMatrixAt(idx, mat);
      instBooks.setColorAt(idx, bookColors[idx]);
    });
    instBooks.instanceMatrix.needsUpdate = true;
    if (instBooks.instanceColor) instBooks.instanceColor.needsUpdate = true;
    archGroup.add(instBooks);
  }

  const stringPoints = [];
  for (let i = 0; i < 96; i++) {
    const ang = (i / 96) * Math.PI * 2;
    const rad = 6.2 + (i % 5) * 3.4;
    const sx = Math.cos(ang) * rad;
    const sz = Math.sin(ang) * rad;
    stringPoints.push(new THREE.Vector3(sx, -46, sz));
    stringPoints.push(new THREE.Vector3(sx, 46, sz));
  }
  const stringGeo = new THREE.BufferGeometry().setFromPoints(stringPoints);
  const stringMat = new THREE.LineBasicMaterial({
    color: 0xffcf7d,
    transparent: true,
    opacity: 0.25
  });
  const stringsMesh = new THREE.LineSegments(stringGeo, stringMat);
  scene.add(stringsMesh);
  tessThree.stringsMesh = stringsMesh;

  const dustCount = 750;
  const dustPositions = new Float32Array(dustCount * 3);
  for (let i = 0; i < dustCount; i++) {
    dustPositions[i * 3] = (Math.random() - 0.5) * 44;
    dustPositions[i * 3 + 1] = (Math.random() - 0.5) * 44;
    dustPositions[i * 3 + 2] = (Math.random() - 0.5) * 44;
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute("position", new THREE.BufferAttribute(dustPositions, 3));
  const dustMat = new THREE.PointsMaterial({
    size: 0.28,
    map: createSoftGlowSprite(),
    transparent: true,
    opacity: 0.8,
    blending: THREE.AdditiveBlending,
    depthWrite: false
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  scene.add(dustPoints);
  tessThree.dustPoints = dustPoints;

  const bookGroup = new THREE.Group();
  scene.add(bookGroup);

  tessThree.renderer = renderer;
  tessThree.scene = scene;
  tessThree.camera = camera;
  tessThree.raycaster = new THREE.Raycaster();
  tessThree.pointerNDC = new THREE.Vector2(99, 99);
  tessThree.bookGroup = bookGroup;
  tessThree.initialized = true;
}

function buildThreeTesseractBooks(genreName) {
  initThreeTesseract();
  if (!tessThree.initialized) return;

  while (tessThree.bookGroup.children.length > 0) {
    tessThree.bookGroup.remove(tessThree.bookGroup.children[0]);
  }
  tessThree.filmBooks = [];
  tessThree.hitTargets = [];
  tessThree.hoveredBook = null;

  const rawList = genreMap.get(genreName) || [];
  const list = rawList.slice().sort((a, b) => {
    const aInt = (a.titolo || "").toLowerCase().includes("interstellar") ? 0 : 1;
    const bInt = (b.titolo || "").toLowerCase().includes("interstellar") ? 0 : 1;
    return aInt - bInt;
  });

  const shelfSlots = [
    { x: -1.1, y: -1.55, z: -8.15, lookX: 0, lookZ: 0 },
    { x:  8.15, y: -1.55, z: -1.1, lookX: 0, lookZ: 0 },
    { x:  1.1, y: -1.55, z:  8.15, lookX: 0, lookZ: 0 },
    { x: -8.15, y: -1.55, z:  1.1, lookX: 0, lookZ: 0 },
    { x:  1.1, y: -1.55, z: -8.15, lookX: 0, lookZ: 0 },
    { x:  8.15, y: -1.55, z:  1.1, lookX: 0, lookZ: 0 },
    { x: -1.1, y: -1.55, z:  8.15, lookX: 0, lookZ: 0 },
    { x: -8.15, y: -1.55, z: -1.1, lookX: 0, lookZ: 0 },
    { x: -1.1, y:  3.25, z: -8.15, lookX: 0, lookZ: 0 },
    { x:  8.15, y:  3.25, z: -1.1, lookX: 0, lookZ: 0 },
    { x:  1.1, y:  3.25, z:  8.15, lookX: 0, lookZ: 0 },
    { x: -8.15, y:  3.25, z:  1.1, lookX: 0, lookZ: 0 }
  ];

  const bookW = 1.25;
  const bookH = 1.88;
  const bookD = 0.30;
  const bookGeo = new THREE.BoxGeometry(bookW, bookH, bookD);
  const hitBoxGeo = new THREE.BoxGeometry(1.75, 2.25, 1.55);

  const pageMat = new THREE.MeshStandardMaterial({
    color: 0xe6dcc8,
    roughness: 0.85,
    metalness: 0.05
  });
  const backCoverMat = new THREE.MeshStandardMaterial({
    color: 0x2b190d,
    roughness: 0.65,
    metalness: 0.2
  });

  list.forEach((film, idx) => {
    const slot = shelfSlots[idx % shelfSlots.length];
    const layerOffset = Math.floor(idx / shelfSlots.length);

    const anchor = new THREE.Group();
    anchor.position.set(slot.x, slot.y + layerOffset * 4.8, slot.z);
    anchor.lookAt(slot.lookX, slot.y + layerOffset * 4.8, slot.lookZ);

    const coverTex = createPosterCanvasTexture(film, fallbackGradients[idx % fallbackGradients.length]);
    const spineTex = createBookSpineTexture(film);

    const coverMat = new THREE.MeshStandardMaterial({
      map: coverTex,
      emissive: 0x221506,
      emissiveIntensity: 0.35,
      roughness: 0.45,
      metalness: 0.1
    });
    const spineMat = new THREE.MeshStandardMaterial({
      map: spineTex,
      emissive: 0xffb84d,
      emissiveIntensity: 0.45,
      roughness: 0.4,
      metalness: 0.35
    });

    const materials = [
      pageMat,
      spineMat,
      pageMat,
      pageMat,
      coverMat,
      backCoverMat
    ];

    const bookPivot = new THREE.Group();
    bookPivot.rotation.y = Math.PI / 2;
    bookPivot.position.set(0, 0, 0);

    const bookMesh = new THREE.Mesh(bookGeo, materials);
    bookPivot.add(bookMesh);

    const glowRingGeo = new THREE.PlaneGeometry(0.75, 2.15);
    const glowRingMat = new THREE.MeshBasicMaterial({
      color: 0xffbe55,
      transparent: true,
      opacity: 0.28,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide
    });
    const glowHalo = new THREE.Mesh(glowRingGeo, glowRingMat);
    glowHalo.position.set(0, 0, 0.65);

    const hitMesh = new THREE.Mesh(
      hitBoxGeo,
      new THREE.MeshBasicMaterial({ visible: false })
    );
    hitMesh.position.set(0, 0, 0.55);

    const bookItem = {
      film,
      anchor,
      bookPivot,
      bookMesh,
      spineMat,
      coverMat,
      glowHalo,
      glowRingMat,
      hitMesh,
      pullProgress: 0,
      phase: idx * 0.9
    };
    hitMesh.userData = { bookItem };
    bookMesh.userData = { bookItem };

    anchor.add(glowHalo);
    anchor.add(bookPivot);
    anchor.add(hitMesh);
    tessThree.bookGroup.add(anchor);

    tessThree.filmBooks.push(bookItem);
    tessThree.hitTargets.push(hitMesh, bookMesh);
  });
}

function openTesseract360(genreName) {
  activeTesseractGenre = genreName;
  activeGenreFolder = null;
  document.getElementById("genreView").classList.remove("open", "visible");
  document.getElementById("tessGenreLabel").textContent = "TESSERACT 360° • " + genreName.toUpperCase();

  tessYaw = 0.13;
  tessPitch = -0.14;
  tessVelYaw = 0;
  tessVelPitch = 0;
  tessFov = 66;
  tessCamPos = { x: 0, y: 0.2, z: 0 };

  buildThreeTesseractBooks(genreName);
  if (tessThree.camera) {
    tessThree.camera.fov = tessFov;
    tessThree.camera.updateProjectionMatrix();
  }

  const tv = document.getElementById("tesseractView");
  tv.classList.add("open");
  requestAnimationFrame(() => {
    tv.classList.add("visible");
  });
}

function exitTesseract360() {
  if (warpState) return;
  const tv = document.getElementById("tesseractView");
  tv.classList.remove("visible");
  setTimeout(() => {
    tv.classList.remove("open");
  }, 280);

  activeTesseractGenre = null;
  tessThree.hoveredBook = null;
  document.getElementById("tessHoverPill").classList.remove("show");

  warpState = {
    mode: "out",
    genreName: "",
    startTime: performance.now(),
    duration: 620,
    startRotY: rotY,
    startRotX: rotX,
    diffY: 0,
    targetRotX: rotX,
    startZoom: 3.4,
    startVpX: W / 2,
    startVpY: H / 2
  };
}

function renderTesseractLoop(t) {
  if (!activeTesseractGenre || !tessThree.initialized) return;

  const moveSpeed = 0.13;
  const forwardX = -Math.sin(tessYaw);
  const forwardZ = -Math.cos(tessYaw);
  const rightX = Math.cos(tessYaw);
  const rightZ = -Math.sin(tessYaw);

  if (keysPressed["KeyW"] || keysPressed["ArrowUp"]) {
    tessCamPos.x += forwardX * moveSpeed;
    tessCamPos.z += forwardZ * moveSpeed;
  }
  if (keysPressed["KeyS"] || keysPressed["ArrowDown"]) {
    tessCamPos.x -= forwardX * moveSpeed;
    tessCamPos.z -= forwardZ * moveSpeed;
  }
  if (keysPressed["KeyA"] || keysPressed["ArrowLeft"]) {
    tessCamPos.x -= rightX * moveSpeed;
    tessCamPos.z -= rightZ * moveSpeed;
  }
  if (keysPressed["KeyD"] || keysPressed["ArrowRight"]) {
    tessCamPos.x += rightX * moveSpeed;
    tessCamPos.z += rightZ * moveSpeed;
  }
  if (keysPressed["KeyE"] || keysPressed["Space"]) {
    tessCamPos.y += moveSpeed * 0.85;
  }
  if (keysPressed["KeyQ"] || keysPressed["ShiftLeft"]) {
    tessCamPos.y -= moveSpeed * 0.85;
  }

  tessCamPos.x = Math.max(-5.5, Math.min(5.5, tessCamPos.x));
  tessCamPos.y = Math.max(-6.5, Math.min(6.5, tessCamPos.y));
  tessCamPos.z = Math.max(-5.5, Math.min(5.5, tessCamPos.z));

  if (!tessDragging) {
    tessYaw += tessVelYaw;
    tessPitch = Math.max(-1.42, Math.min(1.42, tessPitch + tessVelPitch));
    tessVelPitch *= 0.88;
    tessVelYaw *= 0.88;
  }

  tessThree.camera.position.set(tessCamPos.x, tessCamPos.y, tessCamPos.z);
  tessThree.camera.rotation.y = tessYaw;
  tessThree.camera.rotation.x = tessPitch;

  const deg = (((Math.round((-tessYaw * 180) / Math.PI) % 360) + 360) % 360);
  const dirs = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"];
  const dirLabel = dirs[Math.round(deg / 45) % 8];
  document.getElementById("tessCompass").textContent = "360° • " + deg + "° " + dirLabel;

  tessThree.amberLights.forEach(item => {
    item.light.intensity = item.base + Math.sin(t * 0.0018 + item.phase) * 0.35;
  });
  if (tessThree.stringsMesh) {
    tessThree.stringsMesh.material.opacity = 0.22 + Math.sin(t * 0.002) * 0.06;
  }
  if (tessThree.dustPoints) {
    tessThree.dustPoints.rotation.y = t * 0.00004;
    tessThree.dustPoints.position.y = Math.sin(t * 0.0005) * 0.4;
  }

  tessThree.raycaster.setFromCamera(tessThree.pointerNDC, tessThree.camera);
  const hits = tessThree.raycaster.intersectObjects(tessThree.hitTargets, false);
  const hoveredBookItem = (hits.length > 0 && hits[0].object.userData && hits[0].object.userData.bookItem)
    ? hits[0].object.userData.bookItem
    : null;
  tessThree.hoveredBook = hoveredBookItem;

  const hoverPill = document.getElementById("tessHoverPill");
  const mountEl = document.getElementById("tesseractMount");
  if (hoveredBookItem) {
    const hf = hoveredBookItem.film;
    hoverPill.textContent = (hf.anno ? hf.titolo + " (" + hf.anno + ")" : hf.titolo) + " — clicca per la recensione";
    hoverPill.classList.add("show");
    mountEl.style.cursor = "pointer";
  } else {
    hoverPill.classList.remove("show");
    if (!tessDragging) mountEl.style.cursor = "grab";
  }

  const q = searchQuery.trim().toLowerCase();
  tessThree.filmBooks.forEach(item => {
    const isHov = hoveredBookItem === item;
    const f = item.film;
    const matches = !q ||
      f.titolo.toLowerCase().includes(q) ||
      f.regista.toLowerCase().includes(q) ||
      (f.tag || []).some(tg => tg.toLowerCase().includes(q));

    const targetPull = isHov ? 1.0 : 0.0;
    item.pullProgress += (targetPull - item.pullProgress) * 0.14;
    const p = item.pullProgress;

    item.bookPivot.position.z = p * 2.35;
    item.bookPivot.position.y = p * 0.35 + Math.sin(t * 0.0022 + item.phase) * (0.02 + p * 0.06);

    item.bookPivot.rotation.y = (1 - p) * (Math.PI / 2);
    item.bookPivot.rotation.x = -p * 0.08;

    const s = 1.0 + p * 0.65;
    item.bookPivot.scale.setScalar(s);

    const pulse = 0.55 + Math.sin(t * 0.003 + item.phase) * 0.25;
    item.spineMat.emissiveIntensity = matches ? pulse : 0.08;
    item.coverMat.emissiveIntensity = 0.25 + p * 0.45;
    item.glowRingMat.opacity = matches ? (0.22 + (1 - p) * 0.22 * pulse) : 0.04;
  });

  tessThree.renderer.render(tessThree.scene, tessThree.camera);
}

// ============================================================================
// MOTORE ANIMAZIONE "TUNNEL IPERSPAZIO" VERSO LA CARTELLA / TESSERACT
// ============================================================================
let warpState = null;

function renderWarpTunnel(intensity, vpX, vpY, genreLabel) {
  wctx.clearRect(0, 0, W, H);
  if (intensity <= 0.005) {
    warpCanvas.style.opacity = "0";
    return;
  }

  warpCanvas.style.opacity = String(Math.min(1, intensity * 1.35));

  const activeImg = bgLayers[activeBgLayer];
  if (activeImg && activeImg.complete && activeImg.naturalWidth > 0) {
    const iw = activeImg.naturalWidth;
    const ih = activeImg.naturalHeight;
    const baseScale = Math.max(W / iw, H / ih);
    const drawW = iw * baseScale;
    const drawH = ih * baseScale;
    const maxR = Math.hypot(W, H) * 0.65;
    const rings = 14;

    for (let r = rings; r >= 1; r--) {
      const frac = r / rings;
      const ringRadius = maxR * frac;
      const stretch = 1 + intensity * (0.25 + Math.pow(frac, 1.35) * 2.15);
      const twist = Math.sin(intensity * Math.PI) * (frac - 0.35) * 0.16;

      wctx.save();
      wctx.beginPath();
      wctx.arc(vpX, vpY, ringRadius, 0, Math.PI * 2);
      wctx.clip();

      wctx.translate(vpX, vpY);
      wctx.rotate(twist);
      wctx.scale(stretch, stretch);
      wctx.globalAlpha = Math.min(0.85, (BG_CFG.opacity + 0.28 * intensity) * (0.55 + 0.45 * frac));
      wctx.drawImage(activeImg, -drawW / 2, -drawH / 2, drawW, drawH);
      wctx.restore();
    }
  }

  const coreGrad = wctx.createRadialGradient(vpX, vpY, 4, vpX, vpY, Math.max(W, H) * 0.65);
  coreGrad.addColorStop(0, "rgba(255, 244, 214, " + (0.42 * intensity).toFixed(3) + ")");
  coreGrad.addColorStop(0.22, "rgba(230, 184, 92, " + (0.24 * intensity).toFixed(3) + ")");
  coreGrad.addColorStop(0.65, "rgba(10, 14, 26, " + (0.18 * intensity).toFixed(3) + ")");
  coreGrad.addColorStop(1, "rgba(4, 5, 9, " + (0.72 * intensity).toFixed(3) + ")");
  wctx.fillStyle = coreGrad;
  wctx.fillRect(0, 0, W, H);

  const maxLen = Math.hypot(W, H) * 0.72;
  warpStreaks.forEach(st => {
    const progress = (st.distOffset + intensity * st.speed * 1.4) % 1;
    const rStart = 28 + progress * maxLen * 0.65;
    const rEnd = rStart + (35 + intensity * 260) * (0.4 + progress);

    const x1 = vpX + Math.cos(st.angle) * rStart;
    const y1 = vpY + Math.sin(st.angle) * rStart;
    const x2 = vpX + Math.cos(st.angle) * rEnd;
    const y2 = vpY + Math.sin(st.angle) * rEnd;

    const grad = wctx.createLinearGradient(x1, y1, x2, y2);
    if (st.gold) {
      grad.addColorStop(0, "rgba(230, 184, 92, 0)");
      grad.addColorStop(1, "rgba(230, 184, 92, " + (0.75 * intensity).toFixed(3) + ")");
    } else {
      grad.addColorStop(0, "rgba(255, 255, 255, 0)");
      grad.addColorStop(1, "rgba(220, 235, 255, " + (0.68 * intensity).toFixed(3) + ")");
    }

    wctx.strokeStyle = grad;
    wctx.lineWidth = st.width * (0.7 + intensity * 1.1);
    wctx.beginPath();
    wctx.moveTo(x1, y1);
    wctx.lineTo(x2, y2);
    wctx.stroke();
  });

  if (genreLabel && intensity > 0.15) {
    const textScale = 0.85 + intensity * 1.45;
    const textAlpha = Math.sin(Math.min(1, intensity) * Math.PI);
    wctx.save();
    wctx.translate(vpX, vpY);
    wctx.scale(textScale, textScale);
    wctx.font = '400 28px Georgia, "Times New Roman", serif';
    wctx.textAlign = "center";
    wctx.textBaseline = "middle";
    wctx.fillStyle = "rgba(255, 250, 235, " + (textAlpha * 0.92).toFixed(3) + ")";
    wctx.shadowColor = "rgba(230, 184, 92, 0.9)";
    wctx.shadowBlur = 24;
    wctx.fillText(genreLabel.toUpperCase(), 0, 0);
    wctx.restore();
  }
}

function diveIntoGenre(genreName, clusterObj, forceMode) {
  if (warpState) return;
  const c = clusterObj || clusters.find(cl => cl.name.toLowerCase() === genreName.toLowerCase());

  let targetRotY = rotY;
  let targetRotX = rotX;
  if (c) {
    const rxz = Math.hypot(c.x, c.z);
    if (rxz > 0.001) {
      targetRotY = Math.atan2(c.x, c.z) + Math.PI;
      targetRotX = Math.max(-1.2, Math.min(1.2, Math.atan2(-c.y, rxz)));
    }
  }

  let diffY = ((targetRotY - rotY + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (diffY < -Math.PI) diffY += Math.PI * 2;

  hoveredNode = null;
  hoveredCluster = null;
  canvas.style.cursor = "default";

  const targetDestination = forceMode || (isLaLaLandGenre(genreName) ? "lalaland" : (isTesseractGenre(genreName) ? "tesseract" : "grid"));

  warpState = {
    mode: "in",
    destination: targetDestination,
    genreName,
    startTime: performance.now(),
    duration: 1120,
    startRotY: rotY,
    startRotX: rotX,
    diffY,
    targetRotX,
    startZoom: zoom,
    startVpX: c && c.visible ? c.screenX : W / 2,
    startVpY: c && c.visible ? c.screenY : H / 2
  };
}

function exitGenreFolder() {
  if (warpState) return;
  const genreView = document.getElementById("genreView");
  genreView.classList.remove("visible");

  setTimeout(() => {
    genreView.classList.remove("open");
  }, 240);

  activeGenreFolder = null;

  warpState = {
    mode: "out",
    genreName: "",
    startTime: performance.now(),
    duration: 620,
    startRotY: rotY,
    startRotX: rotX,
    diffY: 0,
    targetRotX: rotX,
    startZoom: 3.4,
    startVpX: W / 2,
    startVpY: H / 2
  };
}

function openGenreFolderUI(genreName) {
  activeGenreFolder = genreName;
  activeTesseractGenre = null;
  document.getElementById("tesseractView").classList.remove("open", "visible");
  document.getElementById("tessHoverPill").classList.remove("show");

  const list = genreMap.get(genreName) || [];
  const genreView = document.getElementById("genreView");
  const genrePills = document.getElementById("genrePills");

  document.getElementById("genreTitle").textContent = genreName;

  const media = list.length
    ? (list.reduce((acc, f) => acc + f.voto, 0) / list.length).toFixed(1)
    : "0.0";
  document.getElementById("genreStats").textContent = "voto medio " + media + "/10";

  genrePills.innerHTML = "";
  genres.forEach(g => {
    const btn = document.createElement("button");
    btn.className = "genre-jump-pill" + (g === genreName ? " current" : "");
    btn.textContent = g;
    btn.onclick = () => {
      if (g === activeGenreFolder) return;
      genreView.classList.remove("visible");
      setTimeout(() => {
        genreView.classList.remove("open");
        activeGenreFolder = null;
        zoom = 1.0;
        diveIntoGenre(g, null);
      }, 180);
    };
    genrePills.appendChild(btn);
  });

  renderGenreCards();

  genreView.classList.add("open");
  genreView.scrollTop = 0;
  requestAnimationFrame(() => {
    genreView.classList.add("visible");
  });
}

function renderGenreCards() {
  if (!activeGenreFolder) return;
  const list = genreMap.get(activeGenreFolder) || [];
  const q = searchQuery.trim().toLowerCase();
  const filtered = q
    ? list.filter(f =>
        f.titolo.toLowerCase().includes(q) ||
        f.regista.toLowerCase().includes(q) ||
        (f.tag || []).some(tg => tg.toLowerCase().includes(q))
      )
    : list;

  const folderGrid = document.getElementById("folderGrid");
  folderGrid.innerHTML = "";

  filtered.forEach(f => {
    const card = document.createElement("div");
    card.className = "folder-card";
    card.onclick = () => openFilmModal(f);

    const mediaHtml = f.poster
      ? '<img src="' + encodeAssetUrl(f.poster) + '" alt="" onerror="this.remove()">'
      : '<div class="folder-poster-fallback">' + f.titolo + '</div>';

    const metaLine = (f.anno ? f.anno + " • " : "") + f.regista;
    const excerpt = (f.recensione || "").trim();

    card.innerHTML =
      '<div class="folder-poster-wrap">' +
        mediaHtml +
        '<div class="folder-pop-badge">' + popcornSVG(f.voto) + '</div>' +
      '</div>' +
      '<div class="folder-card-body">' +
        '<div class="folder-card-title">' + f.titolo + '</div>' +
        '<div class="folder-card-meta">' + metaLine + '</div>' +
        (excerpt ? '<div class="folder-card-excerpt">' + excerpt + '</div>' : '') +
      '</div>';

    folderGrid.appendChild(card);
  });
}

// ============================================================================
// PROIEZIONE & RENDERING COSTELLAZIONE 3D
// ============================================================================
function project(x, y, z) {
  const cosY = Math.cos(rotY), sinY = Math.sin(rotY);
  const x1 = x * cosY - z * sinY;
  const z1 = z * cosY + x * sinY;

  const cosX = Math.cos(rotX), sinX = Math.sin(rotX);
  const y2 = y * cosX - z1 * sinX;
  const z2 = z1 * cosX + y * sinX;

  const fov = 720 * zoom;
  const dist = 760;
  const zCam = z2 + dist;
  if (zCam <= 40) return { visible: false };
  const scale = fov / zCam;
  return {
    visible: true,
    x: W / 2 + x1 * scale,
    y: H / 2 + y2 * scale,
    scale,
    z: z2
  };
}

function drawRoundedRect(x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawPosterNode(n, isHovered, isNeighbor, dimmed) {
  const w = n.screenW;
  const h = n.screenH;
  const x = n.screenX - w / 2;
  const y = n.screenY - h / 2;
  const radius = Math.max(3, w * 0.08);

  ctx.save();
  ctx.globalAlpha = dimmed ? 0.2 : 1;

  const glowStrength = isHovered ? 24 : (isNeighbor ? 16 : Math.min(16, 4 + n.connections * 3));
  ctx.shadowColor = (isHovered || isNeighbor) ? "rgba(230, 184, 92, 0.95)" : "rgba(255, 245, 215, 0.55)";
  ctx.shadowBlur = glowStrength;

  drawRoundedRect(x, y, w, h, radius);
  const g = ctx.createLinearGradient(x, y, x + w, y + h);
  g.addColorStop(0, n.grad[0]);
  g.addColorStop(1, n.grad[1]);
  ctx.fillStyle = g;
  ctx.fill();

  ctx.shadowBlur = 0;

  ctx.save();
  drawRoundedRect(x, y, w, h, radius);
  ctx.clip();

  if (n.isImgLoaded()) {
    const iw = n.img.naturalWidth || 2;
    const ih = n.img.naturalHeight || 3;
    const targetRatio = w / h;
    const imgRatio = iw / ih;
    let sx = 0, sy = 0, sw = iw, sh = ih;
    if (imgRatio > targetRatio) {
      sw = ih * targetRatio;
      sx = (iw - sw) / 2;
    } else {
      sh = iw / targetRatio;
      sy = (ih - sh) / 2;
    }
    ctx.drawImage(n.img, sx, sy, sw, sh, x, y, w, h);
  } else {
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    const fontSize = Math.max(7, Math.floor(w * 0.17));
    ctx.font = "700 " + fontSize + "px -apple-system, sans-serif";
    ctx.textAlign = "center";
    const words = (n.film.titolo || "FILM").toUpperCase().split(" ");
    let line = "";
    let ty = y + h * 0.38;
    for (let k = 0; k < words.length && ty < y + h * 0.85; k++) {
      const test = line ? line + " " + words[k] : words[k];
      if (ctx.measureText(test).width > w - 8 && line) {
        ctx.fillText(line, n.screenX, ty);
        line = words[k];
        ty += fontSize + 2;
      } else {
        line = test;
      }
    }
    if (line && ty < y + h * 0.9) {
      ctx.fillText(line, n.screenX, ty);
    }
  }
  ctx.restore();

  drawRoundedRect(x, y, w, h, radius);
  ctx.lineWidth = isHovered ? 1.8 : (isNeighbor ? 1.4 : 1);
  ctx.strokeStyle = isHovered
    ? "#e6b85c"
    : (isNeighbor ? "rgba(230, 184, 92, 0.82)" : "rgba(255, 255, 255, 0.38)");
  ctx.stroke();

  ctx.restore();
}

resize();

function renderLoop(t) {
  if (activeLaLaLandGenre && !warpState) {
    renderLaLaLandLoop(t);
    requestAnimationFrame(renderLoop);
    return;
  }

  if (activeTesseractGenre && !warpState) {
    renderTesseractLoop(t);
    requestAnimationFrame(renderLoop);
    return;
  }

  ctx.clearRect(0, 0, W, H);

  let warpIntensity = 0;
  let vpX = W / 2;
  let vpY = H / 2;

  if (warpState) {
    const elapsed = t - warpState.startTime;
    const rawP = Math.min(1, elapsed / warpState.duration);

    if (warpState.mode === "in") {
      const alignEase = 1 - Math.pow(1 - Math.min(1, rawP / 0.45), 3);
      rotY = warpState.startRotY + warpState.diffY * alignEase;
      rotX = warpState.startRotX + (warpState.targetRotX - warpState.startRotX) * alignEase;

      const diveP = Math.max(0, (rawP - 0.12) / 0.88);
      warpIntensity = Math.pow(diveP, 1.85);
      zoom = warpState.startZoom + Math.pow(diveP, 2.5) * 6.2;

      vpX = warpState.startVpX + (W / 2 - warpState.startVpX) * alignEase;
      vpY = warpState.startVpY + (H / 2 - warpState.startVpY) * alignEase;

      bgLayers.forEach(el => {
        el.style.transform = "scale(" + (1 + warpIntensity * 1.45).toFixed(3) + ")";
      });

      renderWarpTunnel(warpIntensity, vpX, vpY, warpState.genreName);

      if (rawP >= 1) {
        const targetGenre = warpState.genreName;
        const dest = warpState.destination;
        warpState = null;
        renderWarpTunnel(0, W / 2, H / 2, "");
        bgLayers.forEach(el => { el.style.transform = "scale(1)"; });
        zoom = 1.0;
        if (dest === "lalaland") {
          openLaLaLand360(targetGenre);
        } else if (dest === "tesseract") {
          openTesseract360(targetGenre);
        } else {
          openGenreFolderUI(targetGenre);
        }
      }
    } else {
      const outEase = Math.pow(1 - rawP, 2.1);
      warpIntensity = outEase * 0.85;
      zoom = 1.0 + outEase * 2.4;

      bgLayers.forEach(el => {
        el.style.transform = "scale(" + (1 + warpIntensity * 0.9).toFixed(3) + ")";
      });

      renderWarpTunnel(warpIntensity, W / 2, H / 2, "");

      if (rawP >= 1) {
        warpState = null;
        zoom = 1.0;
        renderWarpTunnel(0, W / 2, H / 2, "");
        bgLayers.forEach(el => { el.style.transform = "scale(1)"; });
      }
    }
  } else if (!isDragging && !activeGenreFolder) {
    rotY += velY;
    rotX += velX;
    velX *= 0.92;
    velY = velY * 0.95 + 0.0014 * 0.05;
  }

  bgStars.forEach(s => {
    const p = project(s.x, s.y, s.z);
    if (!p.visible) return;
    const pulse = 0.7 + 0.3 * Math.sin(t * 0.0015 + s.tw);

    if (warpIntensity > 0.06) {
      const dx = p.x - vpX;
      const dy = p.y - vpY;
      const d = Math.hypot(dx, dy) || 1;
      const streakLen = Math.min(180, warpIntensity * (22 + d * 0.38));
      ctx.strokeStyle = "rgba(255, 250, 235, " + Math.min(0.95, s.a * pulse + warpIntensity * 0.45).toFixed(3) + ")";
      ctx.lineWidth = s.r * (1 + warpIntensity * 0.8);
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(p.x + (dx / d) * streakLen, p.y + (dy / d) * streakLen);
      ctx.stroke();
    } else {
      ctx.fillStyle = "rgba(255, 255, 255, " + (s.a * pulse).toFixed(3) + ")";
      ctx.beginPath();
      ctx.arc(p.x, p.y, s.r, 0, Math.PI * 2);
      ctx.fill();
    }
  });

  if (activeGenreFolder && !warpState) {
    requestAnimationFrame(renderLoop);
    return;
  }

  const q = searchQuery.trim().toLowerCase();
  nodes.forEach(n => {
    const p = project(n.x, n.y, n.z);
    n.visible = p.visible;
    if (!p.visible) return;
    n.screenX = p.x;
    n.screenY = p.y;
    n.depth = p.z;
    const boost = 1 + Math.min(0.25, n.connections * 0.05);
    const isHov = hoveredNode === n;
    const hoverScale = isHov ? 1.24 : 1.0;
    n.screenW = Math.max(24, Math.min(96, 42 * p.scale * boost * hoverScale));
    n.screenH = n.screenW * 1.5;
  });

  edges.forEach(e => {
    const na = nodes[e.a];
    const nb = nodes[e.b];
    if (!na.visible || !nb.visible) return;
    const activeEdge =
      (hoveredNode && (hoveredNode === na || hoveredNode === nb)) ||
      (hoveredCluster && na.genre === hoveredCluster.name && nb.genre === hoveredCluster.name);

    ctx.beginPath();
    ctx.moveTo(na.screenX, na.screenY);
    ctx.lineTo(nb.screenX, nb.screenY);
    if (activeEdge) {
      ctx.strokeStyle = "rgba(230, 184, 92, 0.82)";
      ctx.lineWidth = 1.35;
    } else if (e.strong) {
      ctx.strokeStyle = "rgba(230, 184, 92, 0.24)";
      ctx.lineWidth = 0.9;
    } else {
      ctx.strokeStyle = "rgba(255, 255, 255, 0.14)";
      ctx.lineWidth = 0.75;
    }
    ctx.stroke();
  });

  const sortedNodes = nodes.filter(n => n.visible).sort((a, b) => b.depth - a.depth);
  const neighborSet = new Set();
  if (hoveredNode) {
    edges.forEach(e => {
      if (nodes[e.a] === hoveredNode) neighborSet.add(nodes[e.b]);
      if (nodes[e.b] === hoveredNode) neighborSet.add(nodes[e.a]);
    });
  }

  sortedNodes.forEach(n => {
    const matchesSearch = !q ||
      n.film.titolo.toLowerCase().includes(q) ||
      n.film.regista.toLowerCase().includes(q) ||
      n.film.genere.toLowerCase().includes(q) ||
      (n.film.tag || []).some(tg => tg.toLowerCase().includes(q));
    const isHov = hoveredNode === n;
    const isNeighbor = neighborSet.has(n) || (hoveredCluster && n.genre === hoveredCluster.name);
    drawPosterNode(n, isHov, isNeighbor, Boolean(q) && !matchesSearch);
  });

  const sortedClusters = clusters.slice().sort((a, b) => b.z - a.z);
  sortedClusters.forEach(c => {
    const p = project(c.x, c.labelY, c.z);
    const visClusterNodes = c.nodes.filter(nd => nd.visible);
    if (!p.visible || visClusterNodes.length === 0) {
      c.visible = false;
      return;
    }

    let topNode = visClusterNodes[0];
    let minTopEdge = topNode.screenY - topNode.screenH / 2;
    for (let i = 1; i < visClusterNodes.length; i++) {
      const nd = visClusterNodes[i];
      const topEdge = nd.screenY - nd.screenH / 2;
      if (topEdge < minTopEdge) {
        minTopEdge = topEdge;
        topNode = nd;
      }
    }

    const labelX = p.x;
    const labelY = Math.min(p.y, minTopEdge - 24);
    c.visible = true;
    c.screenX = labelX;
    c.screenY = labelY;
    c.depth = p.z;

    const isClusterHov = hoveredCluster === c || (hoveredNode && hoveredNode.genre === c.name);
    const text = c.label;

    ctx.save();
    ctx.font = (isClusterHov ? '600 ' : '500 ') + '11px ui-monospace, SFMono-Regular, Menlo, monospace';
    const textW = ctx.measureText(text).width;
    const padX = 11;
    const pillW = textW + padX * 2;
    const pillH = 22;
    c.hitW = pillW + 10;
    c.hitH = pillH + 10;

    const baseAlpha = Math.max(0.45, Math.min(0.92, p.scale * 0.72));
    const fadeWarp = warpIntensity > 0 ? Math.max(0, 1 - warpIntensity * 1.4) : 1;
    ctx.globalAlpha = fadeWarp;

    const startX = labelX;
    const startY = labelY + pillH / 2;
    const endX = topNode.screenX;
    const endY = minTopEdge;

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(startX, startY);
    ctx.lineTo(endX, endY);
    if (isClusterHov) {
      ctx.strokeStyle = "rgba(230, 184, 92, 0.88)";
      ctx.lineWidth = 1.25;
      ctx.setLineDash([]);
    } else {
      ctx.strokeStyle = "rgba(255, 255, 255, " + (baseAlpha * 0.48).toFixed(2) + ")";
      ctx.lineWidth = 0.95;
      ctx.setLineDash([3, 3]);
    }
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.beginPath();
    ctx.arc(endX, endY, isClusterHov ? 2.4 : 1.7, 0, Math.PI * 2);
    ctx.fillStyle = isClusterHov ? "#e6b85c" : "rgba(255, 255, 255, " + (baseAlpha * 0.75).toFixed(2) + ")";
    ctx.fill();
    ctx.restore();

    drawRoundedRect(labelX - pillW / 2, labelY - pillH / 2, pillW, pillH, 11);
    ctx.fillStyle = isClusterHov ? "rgba(24, 20, 14, 0.92)" : "rgba(10, 12, 18, 0.82)";
    ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = isClusterHov
      ? "rgba(230, 184, 92, 0.95)"
      : "rgba(255, 255, 255, " + (baseAlpha * 0.42).toFixed(2) + ")";
    ctx.stroke();

    ctx.fillStyle = isClusterHov
      ? "#e6b85c"
      : "rgba(243, 244, 246, " + baseAlpha.toFixed(2) + ")";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, labelX, labelY + 0.5);
    ctx.restore();
  });

  requestAnimationFrame(renderLoop);
}
requestAnimationFrame(renderLoop);

function hitTestPoster(px, py) {
  const sorted = nodes.filter(n => n.visible).sort((a, b) => a.depth - b.depth);
  for (const n of sorted) {
    if (
      px >= n.screenX - n.screenW / 2 - 4 &&
      px <= n.screenX + n.screenW / 2 + 4 &&
      py >= n.screenY - n.screenH / 2 - 4 &&
      py <= n.screenY + n.screenH / 2 + 4
    ) {
      return n;
    }
  }
  return null;
}

function hitTestCluster(px, py) {
  const sorted = clusters.filter(c => c.visible).sort((a, b) => a.depth - b.depth);
  for (const c of sorted) {
    if (
      px >= c.screenX - c.hitW / 2 &&
      px <= c.screenX + c.hitW / 2 &&
      py >= c.screenY - c.hitH / 2 &&
      py <= c.screenY + c.hitH / 2
    ) {
      return c;
    }
  }
  return null;
}

// Controlli Costellazione 3D
canvas.addEventListener("pointerdown", e => {
  if (warpState || activeGenreFolder || activeTesseractGenre) return;
  isDragging = true;
  dragMoved = false;
  lastX = e.clientX;
  lastY = e.clientY;
});

window.addEventListener("pointermove", e => {
  if (activeLaLaLandGenre) return;

  if (activeTesseractGenre) {
    if (tessThree.pointerNDC) {
      tessThree.pointerNDC.x = (e.clientX / Math.max(1, W)) * 2 - 1;
      tessThree.pointerNDC.y = -(e.clientY / Math.max(1, H)) * 2 + 1;
    }
    if (tessDragging) {
      const dx = e.clientX - tessLastX;
      const dy = e.clientY - tessLastY;
      if (Math.hypot(dx, dy) > 4) tessDragMoved = true;
      tessYaw += dx * 0.0048;
      tessPitch = Math.max(-1.42, Math.min(1.42, tessPitch + dy * 0.0044));
      tessVelYaw = dx * 0.001;
      tessVelPitch = dy * 0.00085;
      tessLastX = e.clientX;
      tessLastY = e.clientY;
    }
    return;
  }

  if (warpState || activeGenreFolder) return;
  if (isDragging) {
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    if (Math.hypot(dx, dy) > 4) dragMoved = true;
    rotY += dx * 0.0055;
    rotX = Math.max(-1.25, Math.min(1.25, rotX + dy * 0.0055));
    velY = dx * 0.0012;
    velX = dy * 0.0012;
    lastX = e.clientX;
    lastY = e.clientY;
  } else {
    const cl = hitTestCluster(e.clientX, e.clientY);
    if (cl) {
      hoveredCluster = cl;
      hoveredNode = null;
      canvas.style.cursor = "pointer";
    } else {
      hoveredCluster = null;
      hoveredNode = hitTestPoster(e.clientX, e.clientY);
      canvas.style.cursor = hoveredNode ? "pointer" : "grab";
    }
  }
});

window.addEventListener("pointerup", e => {
  if (activeLaLaLandGenre) return;

  if (activeTesseractGenre) {
    if (tessDragging && !tessDragMoved && tessThree.initialized) {
      tessThree.pointerNDC.x = (e.clientX / Math.max(1, W)) * 2 - 1;
      tessThree.pointerNDC.y = -(e.clientY / Math.max(1, H)) * 2 + 1;
      tessThree.raycaster.setFromCamera(tessThree.pointerNDC, tessThree.camera);
      const hits = tessThree.raycaster.intersectObjects(tessThree.hitTargets, false);
      if (hits.length > 0 && hits[0].object.userData && hits[0].object.userData.bookItem) {
        openFilmModal(hits[0].object.userData.bookItem.film);
      }
    }
    tessDragging = false;
    return;
  }

  if (isDragging && !dragMoved && !warpState && !activeGenreFolder) {
    const hitCl = hitTestCluster(e.clientX, e.clientY);
    if (hitCl) {
      diveIntoGenre(hitCl.name, hitCl);
    }
  }
  isDragging = false;
});

// Scena La La Land: clic / tastiera sulle figure
const lalaMount = document.getElementById("lalalandMount");
lalaMount.addEventListener("click", e => {
  const g = e.target.closest(".fig");
  if (g && activeLaLaLandGenre) lalaClick(g);
});
lalaMount.addEventListener("keydown", e => {
  if ((e.key === "Enter" || e.key === " ") && e.target.classList && e.target.classList.contains("fig")) {
    e.preventDefault();
    lalaClick(e.target);
  }
});
window.addEventListener("resize", () => {
  if (!activeLaLaLandGenre) return;
  clearTimeout(lalaResizeTimer);
  lalaResizeTimer = setTimeout(lalaDisegna, 150);
});

// Controlli Three.js Tesseract 360°
const tessMount = document.getElementById("tesseractMount");
tessMount.addEventListener("pointerdown", e => {
  if (!activeTesseractGenre) return;
  tessDragging = true;
  tessDragMoved = false;
  tessLastX = e.clientX;
  tessLastY = e.clientY;
  tessMount.style.cursor = "grabbing";
});

tessMount.addEventListener("wheel", e => {
  if (!activeTesseractGenre || !tessThree.camera) return;
  e.preventDefault();
  tessFov = Math.max(36, Math.min(96, tessFov + e.deltaY * 0.03));
  tessThree.camera.fov = tessFov;
  tessThree.camera.updateProjectionMatrix();
}, { passive: false });

tessMount.addEventListener("touchstart", e => {
  if (e.touches.length === 2) {
    tessPinchDist = Math.hypot(
      e.touches[0].clientX - e.touches[1].clientX,
      e.touches[0].clientY - e.touches[1].clientY
    );
  }
}, { passive: true });

tessMount.addEventListener("touchmove", e => {
  if (!activeTesseractGenre || !tessThree.camera) return;
  if (e.touches.length === 2 && tessPinchDist > 0) {
    const newDist = Math.hypot(
      e.touches[0].clientX - e.touches[1].clientX,
      e.touches[0].clientY - e.touches[1].clientY
    );
    tessFov = Math.max(36, Math.min(96, tessFov * (tessPinchDist / Math.max(1, newDist))));
    tessThree.camera.fov = tessFov;
    tessThree.camera.updateProjectionMatrix();
    tessPinchDist = newDist;
  }
}, { passive: true });

canvas.addEventListener("wheel", e => {
  if (warpState || activeGenreFolder || activeTesseractGenre) return;
  e.preventDefault();
  zoom = Math.max(0.45, Math.min(2.8, zoom - e.deltaY * 0.0009));
}, { passive: false });

canvas.addEventListener("touchstart", e => {
  if (e.touches.length === 2) {
    pinchDist = Math.hypot(
      e.touches[0].clientX - e.touches[1].clientX,
      e.touches[0].clientY - e.touches[1].clientY
    );
  }
}, { passive: true });

canvas.addEventListener("touchmove", e => {
  if (warpState || activeGenreFolder || activeTesseractGenre) return;
  if (e.touches.length === 2 && pinchDist > 0) {
    const newDist = Math.hypot(
      e.touches[0].clientX - e.touches[1].clientX,
      e.touches[0].clientY - e.touches[1].clientY
    );
    zoom = Math.max(0.45, Math.min(2.8, zoom * (newDist / pinchDist)));
    pinchDist = newDist;
  }
}, { passive: true });

function openFilmModal(f) {
  const posterEl = document.getElementById("mPoster");
  if (f.poster) {
    posterEl.src = encodeAssetUrl(f.poster);
    posterEl.style.display = "block";
    posterEl.onerror = () => { posterEl.style.display = "none"; };
  } else {
    posterEl.style.display = "none";
  }

  document.getElementById("mTitle").textContent = f.anno ? f.titolo + " (" + f.anno + ")" : f.titolo;
  document.getElementById("mMeta").textContent = f.regista + "  •  " + f.genere;

  const tagsBox = document.getElementById("mTags");
  tagsBox.innerHTML = "";
  (f.tag || []).forEach(tg => {
    const sp = document.createElement("span");
    sp.className = "tag-pill";
    sp.textContent = "#" + tg;
    tagsBox.appendChild(sp);
  });

  document.getElementById("mPop").innerHTML = popcornSVG(f.voto);
  document.getElementById("mRev").textContent = f.recensione || "Nessuna recensione scritta.";
  document.getElementById("filmModal").classList.add("open");
}

function renderList() {
  const rows = document.getElementById("listRows");
  rows.innerHTML = "";
  const media = FILMS.length ? (FILMS.reduce((a, f) => a + f.voto, 0) / FILMS.length).toFixed(1) : "0.0";
  document.getElementById("listStats").textContent = FILMS.length + " film  •  media " + media + "/10";
  document.getElementById("aboutStats").textContent =
    FILMS.length + " film in archivio  •  " + genres.length + " generi  •  media " + media + "/10";

  FILMS.forEach(f => {
    const row = document.createElement("div");
    row.className = "list-row";
    row.onclick = () => openFilmModal(f);
    const thumb = f.poster
      ? '<img class="list-thumb" src="' + encodeAssetUrl(f.poster) + '" alt="" onerror="this.remove()">'
      : '<div class="list-thumb">' + (f.titolo || "FLM").slice(0, 3).toUpperCase() + '</div>';
    row.innerHTML =
      thumb +
      '<div class="list-main">' +
        '<div class="list-title">' + f.titolo + (f.anno ? " (" + f.anno + ")" : "") + '</div>' +
        '<div class="list-sub">' + f.regista + "  •  " + f.genere + '</div>' +
      '</div>' +
      '<div class="list-pop">' + popcornSVG(f.voto) + '</div>';
    rows.appendChild(row);
  });
}
renderList();

const searchBar = document.getElementById("searchBar");
const searchInput = document.getElementById("searchInput");
document.getElementById("toggleSearch").onclick = () => {
  const open = searchBar.classList.toggle("open");
  if (open) searchInput.focus();
};
searchInput.oninput = e => {
  searchQuery = e.target.value;
  if (activeGenreFolder) renderGenreCards();
};
document.getElementById("clearSearch").onclick = () => {
  searchQuery = "";
  searchInput.value = "";
  searchBar.classList.remove("open");
  if (activeGenreFolder) renderGenreCards();
};

const listView = document.getElementById("listView");
const toggleListBtn = document.getElementById("toggleList");
toggleListBtn.onclick = () => {
  const open = listView.classList.toggle("open");
  toggleListBtn.textContent = open ? "SPACE" : "LIST";
  toggleListBtn.classList.toggle("active", open);
};

document.getElementById("exitGenreBtn").onclick = () => exitGenreFolder();
document.getElementById("exitTesseractBtn").onclick = () => exitTesseract360();
document.getElementById("exitLalaBtn").onclick = () => exitLaLaLand360();

document.getElementById("lalaToGridBtn").onclick = () => {
  if (!activeLaLaLandGenre) return;
  const g = activeLaLaLandGenre;
  activeLaLaLandGenre = null;
  document.getElementById("lalalandView").classList.remove("open", "visible");
  openGenreFolderUI(g);
};

document.getElementById("tessResetCamBtn").onclick = () => {
  tessYaw = 0.13;
  tessPitch = -0.14;
  tessFov = 66;
  tessCamPos = { x: 0, y: 0.2, z: 0 };
  if (tessThree.camera) {
    tessThree.camera.fov = tessFov;
    tessThree.camera.updateProjectionMatrix();
  }
};

document.getElementById("tessToGridBtn").onclick = () => {
  if (!activeTesseractGenre) return;
  const g = activeTesseractGenre;
  openGenreFolderUI(g);
};

document.getElementById("openTesseractFromGrid").onclick = () => {
  if (!activeGenreFolder) return;
  const g = activeGenreFolder;
  openTesseract360(g);
};

document.getElementById("resetView").onclick = () => {
  listView.classList.remove("open");
  toggleListBtn.textContent = "LIST";
  toggleListBtn.classList.remove("active");
  if (activeLaLaLandGenre) {
    exitLaLaLand360();
    return;
  }
  if (activeTesseractGenre) {
    exitTesseract360();
    return;
  }
  if (activeGenreFolder) {
    exitGenreFolder();
    return;
  }
  rotY = 0.25;
  rotX = -0.12;
  zoom = 1.0;
};

document.getElementById("openAbout").onclick = () => document.getElementById("aboutModal").classList.add("open");
document.getElementById("closeAboutModal").onclick = () => document.getElementById("aboutModal").classList.remove("open");
document.getElementById("closeFilmModal").onclick = () => document.getElementById("filmModal").classList.remove("open");

document.getElementById("filmModal").onclick = e => {
  if (e.target.id === "filmModal") e.target.classList.remove("open");
};
document.getElementById("aboutModal").onclick = e => {
  if (e.target.id === "aboutModal") e.target.classList.remove("open");
};

window.addEventListener("keydown", e => {
  if (document.activeElement === searchInput) return;
  keysPressed[e.code] = true;
  if (e.key === "Escape") {
    const filmOpen = document.getElementById("filmModal").classList.contains("open");
    const aboutOpen = document.getElementById("aboutModal").classList.contains("open");
    if (filmOpen || aboutOpen) {
      document.getElementById("filmModal").classList.remove("open");
      document.getElementById("aboutModal").classList.remove("open");
    } else if (activeLaLaLandGenre) {
      exitLaLaLand360();
    } else if (activeTesseractGenre) {
      exitTesseract360();
    } else if (activeGenreFolder) {
      exitGenreFolder();
    }
  }
});

window.addEventListener("keyup", e => {
  keysPressed[e.code] = false;
});
</script>
</body>
</html>"""

if __name__ == "__main__":
    os.makedirs(FILM_DIR, exist_ok=True)
    md_files = trova_file_markdown()
    films = [leggi_film(p) for p in md_files]
    poster_usati = [f["poster"] for f in films if f["poster"]]
    sfondi = trova_sfondi(poster_usati)

    films_json = json.dumps(films, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    sfondi_json = json.dumps(sfondi, ensure_ascii=False).replace("</", "<\\/")
    tess_genres_json = json.dumps([g.lower() for g in GENERI_TESSERACT], ensure_ascii=False)
    lala_genres_json = json.dumps([g.lower() for g in GENERI_LALALAND], ensure_ascii=False)
    collina = trova_collina()
    collina_json = json.dumps(collina, ensure_ascii=False).replace("</", "<\\/")
    if collina:
        print("Collina: uso l'immagine " + collina["img"] + (" (cielo da film/collina.txt)" if collina["impostate"] else " (zona del cielo di prova: usa il pulsante Coordinate)"))
    else:
        print("Collina: nessuna immagine film/collina.jpg, uso la scena disegnata.")
    bg_cfg_json = json.dumps({
        "duration": DURATA_SFONDO,
        "opacity": OPACITA_SFONDO,
        "fade": DISSOLVENZA_SFONDO,
        "blur": SFOCATURA_SFONDO
    })

    replacements = {
        "__FILMS__": films_json,
        "__BGS__": sfondi_json,
        "__BG_CFG__": bg_cfg_json,
        "__TESS_GENRES__": tess_genres_json,
        "__LALA_GENRES__": lala_genres_json,
        "__COLLINA__": collina_json,
    }
    out = re.sub(
        r"__(FILMS|BGS|BG_CFG|TESS_GENRES|LALA_GENRES|COLLINA)__",
        lambda m: replacements[m.group(0)],
        HTML
    )
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(out)

    print("OK! Costellazione 3D + Collina Musical + Tesseract 360 aggiornati:", len(films), "film,", len(sfondi), "GIF di sfondo.")
    if sfondi:
        print("GIF attive:", ", ".join(sfondi))