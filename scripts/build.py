#!/usr/bin/env python3
"""Собирает картинки профиля DaPro Studio на GitHub.

Стиль: монохром, крупная плотная типографика, тонкие линии (как Linear)
и одна мягкая цветная сфера (как ElevenLabs) — её цвета взяты из кольца логотипа.
Каждый блок — в двух вариантах, для светлой и тёмной темы GitHub.

Запуск: python3 scripts/build.py  → файлы в profile/assets/
Нужен fonttools (pip install fonttools) — им в картинки вшивается шрифт Inter.
Логотип — scripts/logo.png, шрифты — scripts/fonts/ (лицензия OFL, см. OFL.txt).
"""
import base64
import html
import io
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "profile", "assets")
LOGO = os.path.join(ROOT, "scripts", "logo.png")

W = 1280
FONT = "DPInter, Inter, 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'SF Mono', ui-monospace, Menlo, Consolas, monospace"

# Пастельные цвета сферы — смягчённое кольцо логотипа.
ORB = ["#8fc8f6", "#b7a3f3", "#f3a9cf", "#ffc59b", "#a8e3c6"]

THEMES = {
    "dark": dict(
        bg="#08090a", surface="#0f1011", surface2="#151618", border="#202124", line="#2a2b2f",
        text="#f7f8f8", muted="#8a8f98", faint="#55595f", head_end="#6f747b",
        btn="#f7f8f8", btn_text="#08090a", glow=0.55, hl=0.28, spot=0.07,
    ),
    "light": dict(
        bg="#f7f7f8", surface="#f7f7f8", surface2="#ffffff", border="#e6e6e8", line="#e1e1e4",
        text="#0b0b0c", muted="#6b6d72", faint="#a6a8ad", head_end="#5c5f64",
        btn="#0b0b0c", btn_text="#ffffff", glow=0.35, hl=0.7, spot=0.0,
    ),
}

BASE_STYLE = f"""
  text {{ font-family: {FONT}; }}
  .disp {{ font-family: DPInterDisplay, {FONT}; }}
  .mono {{ font-family: {MONO}; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes wave {{ 0%,100% {{ transform: scaleY(.35); }} 50% {{ transform: scaleY(1); }} }}
  @keyframes play {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  @keyframes pulse {{ 0%,100% {{ opacity: .4; }} 50% {{ opacity: 1; }} }}
  .pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
"""


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ───────────────────────── шрифт Inter ─────────────────────────
# Картинки на GitHub не могут грузить шрифты по ссылке, поэтому в каждую SVG
# вшивается урезанный Inter: только те буквы, что в ней есть. Нужен fonttools
# (pip install fonttools); без него картинки соберутся на системном шрифте.
FONTS_DIR = os.path.join(ROOT, "scripts", "fonts")
FACES = {  # (семейство, вес) → файл
    ("DPInter", "400"): "Inter-Regular.ttf",
    ("DPInter", "500"): "Inter-Medium.ttf",
    ("DPInter", "600"): "Inter-SemiBold.ttf",
    ("DPInterDisplay", "600"): "InterDisplay-SemiBold.ttf",
}
_TEXT_RE = re.compile(r'<text\b([^>]*)>(.*?)</text>', re.S)


def _subset_face(path, chars):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    opts = subset.Options()
    opts.flavor = "woff"
    opts.hinting = False
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = []
    opts.notdef_outline = True
    font = TTFont(path)
    sub = subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def embed_fonts(doc):
    try:
        import fontTools  # noqa: F401
    except ImportError:
        return doc
    need = {}
    for attrs, content in _TEXT_RE.findall(doc):
        if 'class="mono"' in attrs:
            continue
        weight = re.search(r'font-weight="(\d+)"', attrs).group(1)
        fam = "DPInterDisplay" if 'class="disp"' in attrs and weight == "600" else "DPInter"
        need.setdefault((fam, weight), set()).update(html.unescape(content))
    faces = ""
    for (fam, weight), chars in sorted(need.items()):
        data = _subset_face(os.path.join(FONTS_DIR, FACES[(fam, weight)]), "".join(sorted(chars)))
        faces += (f"  @font-face {{ font-family: '{fam}'; font-weight: {weight}; "
                  f"src: url(data:font/woff;base64,{data}) format('woff'); }}\n")
    return doc.replace("<style>", "<style>\n" + faces, 1)


def svg(w, h, body, defs="", style=""):
    doc = (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">\n'
        f"<style>{BASE_STYLE}{style}</style>\n<defs>{defs}</defs>\n{body}\n</svg>\n"
    )
    return embed_fonts(doc)


def txt(x, y, s, size, color, weight=400, anchor="start", ls=0, cls="", extra=""):
    if not cls and size >= 32:
        cls = "disp"
    c = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x}" y="{y}"{c} font-size="{size}" font-weight="{weight}" fill="{color}" '
        f'text-anchor="{anchor}" letter-spacing="{ls}" {extra}>{esc(s)}</text>'
    )


def label(x, y, s, t, anchor="start"):
    return txt(x, y, s.upper(), 14, t["muted"], 500, anchor, 2.2, "mono")


def orb(t, cx, cy, r, pid, speed=40):
    """Мягкая сфера: размытые пятна внутри круга, блик сверху, свечение вокруг."""
    defs = f"""
<clipPath id="{pid}c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
<filter id="{pid}b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{r * 0.28:.1f}"/></filter>
<filter id="{pid}g" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="{r * 0.45:.1f}"/></filter>
<radialGradient id="{pid}h" cx="0.35" cy="0.25" r="0.75"><stop offset="0" stop-color="#ffffff" stop-opacity="{t['hl']}"/><stop offset="0.6" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
<radialGradient id="{pid}s" cx="0.5" cy="0.5" r="0.5"><stop offset="0.82" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".14"/></radialGradient>
"""
    style = f".{pid}r {{ transform-box: view-box; transform-origin: {cx}px {cy}px; animation: spin {speed}s linear infinite; }}"
    blobs = ""
    for i, c in enumerate(ORB):
        a = math.radians(i * 72)
        bx, by = cx + r * 0.5 * math.cos(a), cy + r * 0.5 * math.sin(a)
        blobs += f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r * 0.62:.1f}" fill="{c}"/>'
    body = f"""
<g opacity="{t['glow']}" filter="url(#{pid}g)"><circle cx="{cx - r * 0.25:.1f}" cy="{cy}" r="{r * 0.8:.1f}" fill="{ORB[0]}"/><circle cx="{cx + r * 0.3:.1f}" cy="{cy + r * 0.2:.1f}" r="{r * 0.7:.1f}" fill="{ORB[2]}"/></g>
<g clip-path="url(#{pid}c)">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="{ORB[1]}"/>
  <g class="{pid}r" filter="url(#{pid}b)">{blobs}</g>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{pid}h)"/>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{pid}s)"/>
</g>"""
    return defs, style, body


def frame_card(w, h, t, r=24, fill=None):
    return (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" '
            f'fill="{fill or t["surface"]}" stroke="{t["border"]}"/>')


# ───────────────────────── шапка ─────────────────────────

def hero(t):
    H = 560
    with open(LOGO, "rb") as f:
        logo = base64.b64encode(f.read()).decode()
    od, os_, ob = orb(t, 1000, 300, 168, "o1", 36)
    defs = f"""
<clipPath id="clip"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<linearGradient id="head" x1="0" y1="0" x2="0.9" y2="1"><stop offset="0.35" stop-color="{t['text']}"/><stop offset="1" stop-color="{t['head_end']}"/></linearGradient>
<radialGradient id="spot" cx="0.5" cy="0" r="0.8"><stop offset="0" stop-color="#ffffff" stop-opacity="{t['spot']}"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
<linearGradient id="fadeLine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t['line']}" stop-opacity="0"/><stop offset="0.5" stop-color="{t['line']}"/><stop offset="1" stop-color="{t['line']}" stop-opacity="0"/></linearGradient>
{od}"""
    body = f"""
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="{t['bg']}"/>
  <rect width="{W}" height="{H}" fill="url(#spot)"/>
  {ob}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="28" stroke="{t['border']}"/>

<image x="64" y="52" width="36" height="36" href="data:image/png;base64,{logo}" xlink:href="data:image/png;base64,{logo}"/>
{txt(112, 77, "DaPro Studio", 20, t['text'], 600, ls=-0.3)}
{label(W - 64, 76, "Бишкек · KG", t, "end")}
<rect x="0" y="120" width="{W}" height="1" fill="url(#fadeLine)"/>

{label(64, 212, "Студия разработки", t)}
{txt(60, 292, "Цифровые продукты", 72, "url(#head)", 600, ls=-2.8)}
{txt(60, 372, "от идеи до запуска", 72, "url(#head)", 600, ls=-2.8)}
{txt(64, 430, "Сайты, мобильные приложения, серверная часть", 22, t['muted'], 400, ls=-0.2)}
{txt(64, 460, "и собственные сервисы на нейросетях.", 22, t['muted'], 400, ls=-0.2)}
"""
    return svg(W, H, body, defs, os_)


# ───────────────────────── заголовок раздела ─────────────────────────

def header(t, num, name, title, aside=None):
    H = 170
    body = f"""
{txt(0, 70, num, 14, t['faint'], 500, ls=2.2, cls='mono')}
{label(34, 70, name, t)}
{txt(-2, 132, title, 46, t['text'], 600, ls=-1.6)}
"""
    if aside:
        for i, line in enumerate(aside):
            body += txt(W, 104 + i * 28, line, 19, t["muted"], 400, "end", -0.1)
    return svg(W, H, body)


# ───────────────────────── продукты ─────────────────────────

def product(t, kind):
    H = 400
    px, py, pw, ph = 664, 40, 576, 320  # панель с картинкой
    defs, style, vis = "", "", ""
    if kind == "video":
        tag, title = "01 · Видео", "DaPro Video"
        desc = ["Пишете историю — сервис рисует героев,", "озвучивает их и собирает короткий", "мультфильм для Shorts, Reels и TikTok."]
        foot = "video.dapro.studio  ↗"
        defs += f"""
<linearGradient id="vg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffc59b"/><stop offset="0.55" stop-color="#f3a9cf"/><stop offset="1" stop-color="#b7a3f3"/></linearGradient>
<clipPath id="mid"><rect x="{px + 238}" y="{py + 34}" width="100" height="178" rx="12"/></clipPath>"""
        style += ".bar { transform-box: fill-box; transform-origin: center; animation: wave 1.4s ease-in-out infinite; }"
        style += ".prog { transform-box: fill-box; transform-origin: left; animation: play 6s linear infinite; }"
        # три кадра 9:16
        for i, dx in enumerate((118, 238, 358)):
            x, y = px + dx, py + 34
            if i == 1:
                vis += f'<g clip-path="url(#mid)"><rect x="{x}" y="{y}" width="100" height="178" fill="url(#vg)"/>'
                vis += f'<circle cx="{x + 50}" cy="{y + 70}" r="22" fill="#ffffff" opacity=".35"/>'
                vis += f'<path d="M{x - 10} {y + 150} Q {x + 40} {y + 118} {x + 110} {y + 146} V {y + 190} H {x - 10} Z" fill="#ffffff" opacity=".28"/></g>'
                vis += f'<rect x="{x + 14}" y="{y + 160}" width="72" height="3" rx="1.5" fill="#ffffff" opacity=".45"/>'
                vis += f'<rect x="{x + 14}" y="{y + 160}" width="72" height="3" rx="1.5" fill="#ffffff" class="prog"/>'
            else:
                vis += f'<rect x="{x + .5}" y="{y + .5}" width="99" height="177" rx="12" fill="{t["surface"]}" stroke="{t["line"]}"/>'
                vis += f'<circle cx="{x + 50}" cy="{y + 70}" r="18" stroke="{t["line"]}"/>'
                vis += f'<path d="M{x} {y + 150} Q {x + 40} {y + 122} {x + 100} {y + 146}" stroke="{t["line"]}"/>'
        # волна голоса
        n = 46
        for i in range(n):
            hgt = 6 + 22 * abs(math.sin(i * 0.55)) * (0.5 + 0.5 * abs(math.sin(i * 0.21)))
            bx = px + 64 + i * 10.4
            vis += (f'<rect x="{bx:.1f}" y="{py + 270 - hgt / 2:.1f}" width="3" height="{hgt:.1f}" rx="1.5" '
                    f'fill="{t["muted"]}" opacity=".55" class="bar" style="animation-delay:-{i * 0.07:.2f}s"/>')
    else:
        tag, title = "02 · Библиотека", "Эл-Китеп"
        desc = ["Электронная библиотека: каталог с поиском,", "читалка с закладками и заметками, задания", "для студентов — в браузере и на телефоне."]
        foot = "Веб  ·  iOS  ·  Android  ·  Панель библиотеки"
        # список книг слева
        for i in range(4):
            y = py + 36 + i * 64
            vis += f'<rect x="{px + 36.5}" y="{y + .5}" width="35" height="47" rx="5" fill="{t["surface"]}" stroke="{t["line"]}"/>'
            vis += f'<rect x="{px + 86}" y="{y + 12}" width="{[110, 90, 120, 80][i]}" height="7" rx="3.5" fill="{t["line"]}"/>'
            vis += f'<rect x="{px + 86}" y="{y + 28}" width="{[70, 60, 84, 52][i]}" height="6" rx="3" fill="{t["line"]}" opacity=".6"/>'
        vis += f'<rect x="{px + 30}" y="{py + 96}" width="210" height="60" rx="10" stroke="{t["muted"]}" stroke-opacity=".35"/>'
        # страница справа
        sx, sy = px + 270, py + 28
        vis += f'<rect x="{sx + .5}" y="{sy + .5}" width="269" height="263" rx="12" fill="{t["surface"]}" stroke="{t["line"]}"/>'
        vis += txt(sx + 24, sy + 40, "ГЛАВА 3", 11, t["muted"], 500, ls=2, cls="mono")
        vis += f'<rect x="{sx + 24}" y="{sy + 56}" width="150" height="10" rx="5" fill="{t["text"]}" opacity=".8"/>'
        widths = [214, 200, 220, 180, 210, 196, 140]
        for i, wdt in enumerate(widths):
            y = sy + 88 + i * 20
            if i == 3:
                vis += f'<rect x="{sx + 20}" y="{y - 6}" width="{wdt + 8}" height="18" rx="4" fill="#a8e3c6" opacity=".45"/>'
            vis += f'<rect x="{sx + 24}" y="{y}" width="{wdt}" height="6" rx="3" fill="{t["line"]}"/>'
        vis += f'<path d="M{sx + 228} {sy} v 30 l 9 -7 l 9 7 v -30 z" fill="#7fd3a8"/>'
        vis += f'<rect x="{sx + 24}" y="{sy + 238}" width="222" height="3" rx="1.5" fill="{t["line"]}"/>'
        vis += f'<rect x="{sx + 24}" y="{sy + 238}" width="132" height="3" rx="1.5" fill="{t["text"]}" opacity=".7"/>'

    body = frame_card(W, H, t)
    body += f'<rect x="{px + .5}" y="{py + .5}" width="{pw - 1}" height="{ph - 1}" rx="16" fill="{t["surface2"]}" stroke="{t["border"]}"/>'
    body += vis
    body += label(56, 84, tag, t)
    body += txt(54, 156, title, 48, t["text"], 600, ls=-1.8)
    for i, line in enumerate(desc):
        body += txt(56, 204 + i * 30, line, 20, t["muted"], 400, ls=-0.1)
    if kind == "video":
        body += f'<circle cx="62" cy="{H - 61}" r="4.5" fill="#46c37f" class="pulse"/>'
        body += txt(76, H - 55, "Работает", 17, t["muted"], 500)
        body += f'<rect x="168" y="{H - 64}" width="1" height="18" fill="{t["line"]}"/>'
        body += txt(186, H - 55, foot, 17, t["text"], 500)
    else:
        body += txt(56, H - 55, foot, 17, t["muted"], 500)
    return svg(W, H, body, defs, style)


# ───────────────────────── услуги ─────────────────────────

def icon(kind, x, y, c):
    s = f'stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    g = f'<g transform="translate({x} {y})">'
    if kind == "web":
        g += f'<rect x="2" y="5" width="28" height="22" rx="3.5" {s}/><path d="M2 11 h28 M13 16.5 l-3 3 l3 3 M19 16.5 l3 3 l-3 3" {s}/>'
    elif kind == "mobile":
        g += f'<rect x="8" y="2" width="16" height="28" rx="3.5" {s}/><path d="M14 25 h4" {s}/>'
    elif kind == "server":
        g += f'<rect x="3" y="4" width="26" height="10" rx="2.5" {s}/><rect x="3" y="18" width="26" height="10" rx="2.5" {s}/><path d="M8 9 h1 M8 23 h1 M15 9 h9 M15 23 h9" {s}/>'
    elif kind == "ai":
        g += f'<path d="M14 3 l2.6 7.4 l7.4 2.6 l-7.4 2.6 l-2.6 7.4 l-2.6 -7.4 l-7.4 -2.6 l7.4 -2.6 z" {s}/><path d="M25 20 l1.3 3.7 l3.7 1.3 l-3.7 1.3 l-1.3 3.7 l-1.3 -3.7 l-3.7 -1.3 l3.7 -1.3 z" {s}/>'
    return g + "</g>"


def columns(t, items, H, numbered=False):
    col = W / 4
    body = f'<rect x="0" y="0.5" width="{W}" height="1" fill="{t["border"]}"/>'
    for i, (kind, title, desc) in enumerate(items):
        x = i * col + (0 if i == 0 else 32)
        if i:
            body += f'<rect x="{i * col:.1f}" y="0" width="1" height="{H}" fill="{t["border"]}"/>'
        if numbered:
            body += txt(x, 52, f"0{i + 1}", 15, t["faint"], 500, ls=1.5, cls="mono")
        else:
            body += icon(kind, x, 30, t["text"])
        body += txt(x, 112, title, 22, t["text"], 600, ls=-0.5)
        for j, line in enumerate(desc):
            body += txt(x, 146 + j * 26, line, 17, t["muted"], 400, ls=-0.1)
    return body


def services(t):
    H = 206
    items = [
        ("web", "Сайты и веб-сервисы", ["Личные кабинеты, админки,", "сервисы с оплатой."]),
        ("mobile", "Мобильные приложения", ["iOS и Android сразу —", "от прототипа до магазинов."]),
        ("server", "Серверная часть", ["API, базы данных,", "интеграции и платежи."]),
        ("ai", "Нейросети", ["Картинки, голос и видео", "внутри вашего продукта."]),
    ]
    return svg(W, H, columns(t, items, H))


def process(t):
    H = 206
    items = [
        (None, "Разбираемся", ["Цели, сроки и бюджет —", "на первой встрече."]),
        (None, "Проектируем", ["Прототип экранов", "и честная оценка."]),
        (None, "Разрабатываем", ["По этапам, с показом", "результата по ходу."]),
        (None, "Запускаем", ["Выкладываем, следим", "и развиваем дальше."]),
    ]
    return svg(W, H, columns(t, items, H, numbered=True))


# ───────────────────────── технологии ─────────────────────────

def stack(t):
    H = 120
    names = ["Go", "TypeScript", "React", "Next.js", "React Native", "Python", "PostgreSQL", "Docker"]
    body = f'<rect x="0" y="0.5" width="{W}" height="1" fill="{t["border"]}"/><rect x="0" y="{H - 1.5}" width="{W}" height="1" fill="{t["border"]}"/>'
    slot = W / len(names)
    for i, n in enumerate(names):
        body += txt(slot * i + slot / 2, H / 2 + 8, n, 22, t["muted"], 500, "middle", -0.4)
    return svg(W, H, body)


# ───────────────────────── призыв ─────────────────────────

def cta(t):
    H = 440
    od, os_, ob = orb(t, 640, 108, 52, "o2", 24)
    defs = f"""
<clipPath id="clip"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<radialGradient id="spot" cx="0.5" cy="0" r="0.8"><stop offset="0" stop-color="#ffffff" stop-opacity="{t['spot']}"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
{od}"""
    body = f"""
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="{t['bg']}"/>
  <rect width="{W}" height="{H}" fill="url(#spot)"/>
  {ob}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="28" stroke="{t['border']}"/>
{txt(640, 238, "Расскажите о задаче", 56, t['text'], 600, "middle", -2)}
{txt(640, 284, "Ответим, предложим решение, сроки и стоимость.", 21, t['muted'], 400, "middle", -0.2)}
<rect x="{640 - 118}" y="318" width="236" height="56" rx="28" fill="{t['btn']}"/>
{txt(640, 352, "Написать нам  →", 19, t['btn_text'], 600, "middle", -0.2)}
{txt(640, 408, "info@dapro.studio", 15, t['faint'], 500, "middle", 1, cls="mono")}
"""
    return svg(W, H, body, defs, os_)


BLOCKS = {
    "hero": hero,
    "h-products": lambda t: header(t, "01", "Продукты", "Свои сервисы",
                                   ["Делаем для себя так же,", "как для заказчиков."]),
    "product-video": lambda t: product(t, "video"),
    "product-kitep": lambda t: product(t, "kitep"),
    "h-services": lambda t: header(t, "02", "Услуги", "Разработка на заказ",
                                   ["Одна команда от первой встречи", "до запуска и поддержки."]),
    "services": services,
    "h-process": lambda t: header(t, "03", "Процесс", "Как мы работаем"),
    "process": process,
    "h-stack": lambda t: header(t, "04", "Технологии", "На чём пишем"),
    "stack": stack,
    "cta": cta,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".svg"):
            os.remove(os.path.join(OUT, f))
    for name, fn in BLOCKS.items():
        for theme, t in THEMES.items():
            with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(fn(t))
    print(f"готово: {len(BLOCKS) * len(THEMES)} файлов в {OUT}")


if __name__ == "__main__":
    main()
