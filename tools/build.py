#!/usr/bin/env python3
"""Builds every SVG in assets/ (dark and light) for the profile README.

    pip install fonttools brotli uharfbuzz pillow
    python3 tools/build.py

GitHub shows the panels as <img>, so they can't load fonts or run scripts:
all type is outlined and all motion is CSS. The fonts are downloaded to
.cache/ on the first run and are not part of this repository.

Every panel's resting state (no animation, reduced motion) is a complete picture.
"""
import io, json, math, pathlib, random, tarfile, urllib.request
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
CACHE.mkdir(exist_ok=True)
SITE = "https://artechio.com/assets/media/2025/05/"
NPM = "https://registry.npmjs.org/@fontsource/"

# ------------------------------------------------------------------ type

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read()

def load(name, url, member=None, wght=None):
    p = CACHE / f"{name}.ttf"
    if not p.exists():
        data = fetch(url)
        if member:
            data = tarfile.open(fileobj=io.BytesIO(data)).extractfile(f"package/files/{member}").read()
        f = TTFont(io.BytesIO(data))
        if wght:
            f = instantiateVariableFont(f, {"wght": wght})
        f.flavor = None
        f.save(p)
    return Face(p)

class Face:
    def __init__(self, path):
        self.path = path
        self.tt = TTFont(path)
        self.gs, self.order = self.tt.getGlyphSet(), self.tt.getGlyphOrder()
        self.upm = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(path.read_bytes()))

    def shape(self, s):
        b = hb.Buffer(); b.add_str(s); b.guess_segment_properties()
        hb.shape(self.hb, b)
        return [(self.order[i.codepoint], p.x_advance, p.x_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)]

    def width(self, s, size, track=0):
        g = self.shape(s)
        return sum(a for _, a, _ in g) * size / self.upm + track * size * (len(g) - 1)

    def d(self, s, x, y, size, track=0, anchor="start"):
        w = self.width(s, size, track)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        k = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for g, adv, off in self.shape(s):
            self.gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x + off * k, y)))
            x += adv * k + track * size
        return pen.getCommands()

display = load("clash-500", SITE + "ClashDisplay-Variable.woff2", wght=500)
heavy   = load("clash-600", SITE + "ClashDisplay-Variable.woff2", wght=600)
body    = load("satoshi-500", SITE + "Satoshi-Variable.woff2", wght=500)
label   = load("satoshi-700", SITE + "Satoshi-Variable.woff2", wght=700)
serif   = load("serif-i", NPM + "instrument-serif/-/instrument-serif-5.2.8.tgz", "instrument-serif-latin-400-italic.woff2")
mono    = load("mono", NPM + "ibm-plex-mono/-/ibm-plex-mono-5.2.7.tgz", "ibm-plex-mono-latin-500-normal.woff2")

def text(face, s, x, y, size, fill, track=0, anchor="start", extra=""):
    return f'<path fill="{fill}" {extra} d="{face.d(s, x, y, size, track, anchor)}"/>'

# ------------------------------------------------------------------ colour

class T: pass
def theme(**k):
    t = T(); t.__dict__.update(k); return t
THEMES = {
    "dark":  theme(name="dark", bg="#000000", ink="#f2f2f2", ink2="#b6bab8", dim="#929b96", line="#262a28",
                   green="#00c49a", hi="#2bdcb2", tint="#05231c", raise_="#0e1311", glow="#ffffff", glow_o=.17, faint="#1b5445"),
    "light": theme(name="light", bg="#e9eeeb", ink="#111714", ink2="#3f4844", dim="#5d6763", line="#c6cfca",
                   green="#007a5f", hi="#006b53", tint="#cfe5dc", raise_="#dfe6e2", glow="#ffffff", glow_o=.95, faint="#9fc3b6"),
}
SELECT, ON_SELECT = "#61ce70", "#04110c"

def svg(t, w, h, title, desc, css, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title><desc id="d">{desc}</desc>
<style>{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="{w}" height="{h}" fill="{t.bg}"/>
{content}
</svg>
'''

def cursor(color, name=None, on="#ffffff", size=19):
    s = f'<path d="M0 0 L7.5 21 L11 12.2 L19.8 8.7 Z" fill="{color}" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/>'
    if name:
        w = label.width(name, size) + 20
        s += f'<rect x="14" y="22" width="{w:.1f}" height="31" rx="5" fill="{color}"/>' + text(label, name, 24, 44, size, on)
    return s

EASE = "cubic-bezier(.22,1,.36,1)"
INOUT = "cubic-bezier(.65,0,.35,1)"

# ------------------------------------------------------------------ 1. intro

def intro(t):
    W, H = 1200, 690
    size = 92
    top = "Exploring the boundaries of"
    size = size * 1010 / display.width(top, size, -.035)
    tech_w = display.width("TECHNOLOGY", size, -.035)
    box_w, box_h, gap = 292, 134, 26
    x0 = (W - box_w - gap - tech_w) / 2
    bx, by = x0, 318
    base2 = by + box_h / 2 + size * .345
    art_size = 126
    aw = serif.width("Art &", art_size)
    ax, ay = bx + (box_w - aw) / 2, by + 104

    # the same word, sampled into coarse coloured pixels
    px = 7
    im = Image.new("L", (box_w * 2, box_h * 2)); dr = ImageDraw.Draw(im)
    dr.text(((ax - bx) * 2, (ay - by) * 2), "Art &", font=ImageFont.truetype(str(serif.path), art_size * 2), fill=255, anchor="ls")
    im = im.resize((box_w // px, box_h // px), Image.BOX)
    warm = ["#ff6b00", "#ff8a1f", "#ffb01f", "#f5c518", "#ffe9b8"]
    cool = ["#1b4fe0", "#2f6bff", "#4c86ff", "#22d3ee", "#ffe9b8"]
    if t.name == "light":
        warm, cool = ["#e85d00", "#f07400", "#e08a00", "#c99700", "#b34700"], ["#1b4fe0", "#2f6bff", "#103bb8", "#0aa5c0", "#0b2f94"]
    rnd = random.Random(7)
    layers = [{}, {}]
    for y in range(im.height):
        for x in range(im.width):
            if im.getpixel((x, y)) > 88:
                pal = cool if x / im.width > .6 else warm
                for L in layers:
                    L.setdefault(rnd.choice(pal), []).append(f"M{bx + x * px:.0f} {by + 4 + y * px}h{px}v{px}h-{px}z")
    pix = "".join(f'<g class="pl{i}">' + "".join(f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in L.items()) + "</g>" for i, L in enumerate(layers))

    cx, cy = bx + box_w / 2, by + box_h / 2
    tx, ty = cx - 52, by + box_h + 11   # toolbar
    handles = "".join(f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" fill="#fff" stroke="{SELECT}" stroke-width="2"/>'
                      for x in (bx, bx + box_w) for y in (by, by + box_h))
    css = f'''
.box{{transform-box:view-box;transform-origin:{cx:.0f}px {cy:.0f}px;transform:rotate(-3.5deg);animation:drop 1.5s {EASE} .3s backwards}}
@keyframes drop{{0%{{transform:translate(-150px,190px) rotate(9deg);opacity:0}}18%{{opacity:1}}100%{{transform:rotate(-3.5deg)}}}}
.solid{{opacity:0;animation:solid 13s steps(1) infinite}}
@keyframes solid{{0%{{opacity:1}}24%{{opacity:0}}82%,100%{{opacity:1}}}}
.pix{{animation:pix 13s steps(1) infinite}}
@keyframes pix{{0%{{opacity:0}}24%{{opacity:1}}82%,100%{{opacity:0}}}}
.pl1{{opacity:0;animation:pl 1.1s steps(1) infinite}}@keyframes pl{{0%{{opacity:0}}50%{{opacity:1}}}}
.knob{{transform:translateX(16px);animation:knob 13s {EASE} infinite}}
@keyframes knob{{0%,24%{{transform:none}}26%,82%{{transform:translateX(16px)}}84%,100%{{transform:none}}}}
.cur{{opacity:0;animation:cur 13s {INOUT} infinite}}
@keyframes cur{{0%{{opacity:0;transform:translate(-150px,190px)}}4%{{opacity:1}}12%{{opacity:1;transform:translate(40px,30px)}}22%{{opacity:1;transform:none}}24%{{opacity:1;transform:scale(.82)}}26%{{opacity:1;transform:none}}38%{{opacity:1;transform:translate(330px,-8px)}}68%{{opacity:1;transform:translate(300px,4px)}}80%{{opacity:1;transform:none}}82%{{opacity:1;transform:scale(.82)}}84%{{opacity:1;transform:none}}96%,100%{{opacity:0;transform:translate(330px,0)}}}}
.beam{{opacity:0;animation:beam 9s linear infinite}}
@keyframes beam{{0%{{transform:translateY(-160px);opacity:1}}45%,100%{{transform:translateY({H}px);opacity:1}}}}
'''
    grid = "".join(f'<path d="M{x} 0V{H}" stroke="{t.green}" stroke-opacity=".17"/>' for x in (120, 440, 760, 1080))
    c = f'''<defs>
<radialGradient id="g" cx="600" cy="90" r="330" gradientUnits="userSpaceOnUse"><stop stop-color="{t.glow}" stop-opacity="{t.glow_o}"/><stop offset="1" stop-color="{t.glow}" stop-opacity="0"/></radialGradient>
<linearGradient id="a"><stop stop-color="{t.ink}" stop-opacity="0"/><stop offset=".5" stop-color="{t.ink}" stop-opacity=".6"/><stop offset="1" stop-color="{t.ink}" stop-opacity="0"/></linearGradient>
<linearGradient id="b" x2="0" y2="1"><stop stop-color="{t.hi}" stop-opacity="0"/><stop offset="1" stop-color="{t.hi}"/></linearGradient>
<linearGradient id="sw"><stop offset=".25" stop-color="#ff6b00"/><stop offset=".25" stop-color="#f5c518"/><stop offset=".5" stop-color="#f5c518"/><stop offset=".5" stop-color="#22d3ee"/><stop offset=".75" stop-color="#22d3ee"/><stop offset=".75" stop-color="#2f6bff"/></linearGradient>
<clipPath id="hc"><path d="M0 230Q600 -90 1200 230V{H}H0Z"/></clipPath></defs>
{grid}<rect class="beam" x="1079" y="0" width="2" height="160" fill="url(#b)"/><rect class="beam" style="animation-delay:4.5s" x="119" y="0" width="2" height="160" fill="url(#b)"/>
<rect width="{W}" height="{H}" fill="url(#g)" clip-path="url(#hc)"/><path d="M90 185Q600 -45 1110 185" fill="none" stroke="url(#a)" stroke-width="1.5"/>
{text(display, "Artech I/O", 600, 132, 34, t.ink, -.03, "middle")}
{text(display, top, 600, 262, size, t.ink, -.035, "middle")}
{text(display, "TECHNOLOGY", bx + box_w + gap, base2, size, t.ink, -.035)}
<g class="box"><rect x="{bx:.1f}" y="{by}" width="{box_w}" height="{box_h}" fill="none" stroke="{SELECT}" stroke-width="2.5"/>
<path d="M{bx - 1:.1f} {by}v-27a5 5 0 0 1 5-5h50a5 5 0 0 1 5 5v27z" fill="{SELECT}"/>{text(label, "Text", bx + 11, by - 9, 20, ON_SELECT)}
<g class="solid">{text(serif, "Art &", ax, ay, art_size, t.ink)}</g><g class="pix" shape-rendering="crispEdges">{pix}</g>{handles}
<rect x="{tx:.1f}" y="{ty}" width="104" height="36" rx="18" fill="{SELECT}"/><circle cx="{tx + 19:.1f}" cy="{ty + 18}" r="8" fill="#fff"/>
<rect x="{tx + 35:.1f}" y="{ty + 8}" width="36" height="20" rx="10" fill="#0d3b22"/><circle class="knob" cx="{tx + 45:.1f}" cy="{ty + 18}" r="7.5" fill="#fff"/>
<circle cx="{tx + 86:.1f}" cy="{ty + 18}" r="8" fill="url(#sw)"/></g>
{text(body, "Brand, product and the systems behind them,", 600, 572, 28, t.ink2, 0, "middle")}
{text(body, "designed, built and launched by Sajjad Taghizade.", 600, 610, 28, t.ink2, 0, "middle")}
<g transform="translate({tx + 55:.1f} {ty + 20})"><g class="cur">{cursor(t.green, "Sajjad", "#04110c" if t.name == "dark" else "#fff")}</g></g>'''
    return svg(t, W, H, "Exploring the boundaries of Art &amp; Technology",
               "The words Art &amp; sit in a tilted selection box. A cursor named Sajjad switches them between italic serif and coloured pixels.", css, c)

# ------------------------------------------------------------------ 2. team

ROLES = [  # role, colour, label colour, scattered position (tile's top left)
    ("Brand strategist",    "#ff5e5e", "#1a0303", (470, 24)),
    ("Identity designer",   "#d0bfff", "#150a33", (692, 28)),
    ("Web designer",        "#c3e060", "#141c00", (985, 22)),
    ("Product designer",    "#6c38ff", "#ffffff", (60, 300)),
    ("Web developer",       "#2cc0ff", "#00202e", (420, 250)),
    ("Front-end developer", "#f5c518", "#1f1800", (960, 262)),
    ("Back-end developer",  "#ff8a1f", "#221000", (250, 496)),
    ("Automation engineer", "#00c49a", "#04110c", (520, 492)),
    ("Project manager",     "#b04bff", "#ffffff", (880, 478)),
]

def team(t):
    W, H = 1200, 720
    grid = json.loads((ROOT / "tools/portrait.json").read_text())[t.name]
    cell, X, Y = 9, 632, 108
    cuts = [0, 19, 37, 56]
    D = 16
    tone = t.green if t.name == "dark" else t.ink
    css, tiles, cursors = "", "", ""
    for i, (role, col, on, (sx, sy)) in enumerate(ROLES):
        r, c = divmod(i, 3)
        x0, x1, y0, y1 = cuts[c], cuts[c + 1], cuts[r], cuts[r + 1]
        d = ""
        for y in range(y0, y1):
            for x in range(x0, x1):
                q = grid[y][x] * cell / 2
                if q < .35: continue
                d += f"M{X + (x + .5) * cell - q:.1f} {Y + (y + .5) * cell:.1f}a{q:.1f} {q:.1f} 0 1 0 {2 * q:.1f} 0a{q:.1f} {q:.1f} 0 1 0-{2 * q:.1f} 0"
        ox, oy, w, h = X + x0 * cell, Y + y0 * cell, (x1 - x0) * cell, (y1 - y0) * cell
        dx, dy = sx - ox, sy - oy
        a, b = 13 + i * 3.4, 23 + i * 3.4
        wob = 9 if i % 2 else -9
        css += f'''.t{i}{{animation:t{i} {D}s infinite}}
@keyframes t{i}{{0%{{transform:translate({dx}px,{dy}px);animation-timing-function:ease-in-out}}{a:.1f}%{{transform:translate({dx + wob}px,{dy - wob}px);animation-timing-function:{INOUT}}}{b:.1f}%,93%{{transform:none;animation-timing-function:{INOUT}}}100%{{transform:translate({dx}px,{dy}px)}}}}
.f{i}{{animation:f{i} {D}s infinite}}@keyframes f{i}{{0%,{b + 1:.1f}%{{fill:{col if t.name == "dark" else t.ink}}}{b + 6:.1f}%,94%{{fill:{tone}}}100%{{fill:{col if t.name == "dark" else t.ink}}}}}
.c{i}{{opacity:0;animation:c{i} {D}s infinite}}@keyframes c{i}{{0%,{b + 1:.1f}%{{opacity:1}}{b + 4:.1f}%,95%{{opacity:0}}100%{{opacity:1}}}}
'''
        lw = label.width(role, 19) + 34
        cx = ox + w - 26
        if sx + w - 26 + lw > W - 12: cx = ox + (W - 12 - lw - sx)
        tiles += f'<g class="t{i}"><path class="f{i}" fill="{tone}" d="{d}"/><g class="c{i}"><rect x="{ox}" y="{oy}" width="{w}" height="{h}" fill="none" stroke="{col}" stroke-width="2"/></g></g>'
        cursors += f'<g class="t{i}"><g class="c{i}"><g transform="translate({cx:.1f} {oy + h - 16})">{cursor(col, role, on)}</g></g></g>'
    css += f'''.nine{{opacity:0;animation:nine {D}s infinite}}@keyframes nine{{0%,50%{{opacity:1;transform:none}}52%,95%{{opacity:0;transform:translateY(-26px)}}95.1%{{opacity:0;transform:none}}97%,100%{{opacity:1;transform:none}}}}
.one{{animation:one {D}s {EASE} infinite}}@keyframes one{{0%,51%{{opacity:0;transform:translateY(34px)}}55%,94%{{opacity:1;transform:none}}96%,100%{{opacity:0;transform:none}}}}
.fact{{animation:fact {D}s infinite}}@keyframes fact{{0%,54%{{opacity:0}}59%,92%{{opacity:1}}94%,100%{{opacity:0}}}}
.me{{animation:me {D}s {EASE} infinite}}@keyframes me{{0%,52%{{opacity:0;transform:translate(60px,60px)}}57%,92%{{opacity:1;transform:none}}94%,100%{{opacity:0;transform:none}}}}'''
    hs = 92
    facts = [("Studio", "Artech I/O"), ("On GitHub", "Since 2014"), ("Based", "Global"), ("Builds", "Local-first, private by default")]
    f = "".join(text(body, k, 56, 452 + i * 44, 25, t.dim) + text(body, v, 196, 452 + i * 44, 25, t.ink) for i, (k, v) in enumerate(facts))
    on = "#04110c" if t.name == "dark" else "#fff"
    c = f'''{text(display, "A team", 52, 156, hs, t.ink, -.035)}{text(display, "of", 52, 250, hs, t.ink, -.035)}
<g transform="translate({52 + display.width("of ", hs, -.035):.1f} 250)"><g class="nine">{text(display, "nine", 0, 0, hs, t.ink, -.035)}</g><g class="one">{text(display, "one", 0, 0, hs, t.ink, -.035)}</g></g>
<g class="fact">{text(body, "Self-taught, and still too curious to stop.", 56, 330, 25, t.ink2)}<path d="M56 392H560" stroke="{t.line}" stroke-width="1.5"/>{f}</g>
{tiles}{cursors}<g transform="translate({X + 418} {Y + 452})"><g class="me">{cursor(t.green, "Sajjad", on)}</g></g>'''
    return svg(t, W, H, "A team of nine, a team of one",
               "Nine cursors, from brand strategist to project manager, each drag a piece of a halftone portrait into place. Together they make one person: Sajjad Taghizade.", css, c)

# ------------------------------------------------------------------ 3. numbers

STATS = [("200+", "Brand identities"), ("50+", "Websites"), ("1,000+", "Artworks"), ("~5,000", "Deliverables"), ("12+", "Years"), ("6", "Countries")]

def numbers(t):
    W, H = 1200, 640
    cw, ch, gh = 8, 12, 432       # character cell, height of the ASCII field
    cols, rows = W // cw, gh // ch
    slot, D = 3.2, 3.2 * len(STATS)
    p = 100 / len(STATS)
    chars = {"a": ("0", 13), "b": ("%", 12), "c": ("=", 12), "e": (":", 12)}
    defs = "".join(f'<path id="{k}" d="{mono.d(s, 0, 0, z, 0, "middle")}"/>' for k, (s, z) in chars.items())
    core = "#bfeee0" if t.name == "dark" else "#00604a"
    mid = t.green
    css = f'''.s{{opacity:0}}.s0{{opacity:1}}
.w{{opacity:0}}.w0{{opacity:1}}.w{{animation:w {D}s {EASE} infinite backwards}}
@keyframes w{{0%{{opacity:0;transform:translateY(26px)}}{p * .22:.2f}%,{p * .86:.2f}%{{opacity:1;transform:none}}{p * .98:.2f}%,100%{{opacity:0;transform:none}}}}
.l{{animation:l {D}s infinite}}@keyframes l{{0%,{p * .95:.2f}%{{fill:{t.hi}}}{p * 1.05:.2f}%,100%{{fill:{t.ink}}}}}
'''
    K = 5
    for k in range(K):   # each fifth of the characters flickers on at its own moment
        a = p * (.02 + k * .045)
        css += f'.k{k}{{animation:k{k} {D}s steps(1) infinite backwards}}@keyframes k{k}{{0%{{opacity:0}}{a:.2f}%{{opacity:.5}}{a + p * .05:.2f}%{{opacity:0}}{a + p * .09:.2f}%{{opacity:1}}{p * (.84 + k * .03):.2f}%,100%{{opacity:0}}}}\n'
    rnd = random.Random(3)
    out, words, row = "", "", ""
    ss = 4
    for i, (num, name) in enumerate(STATS):
        size = min(430, 430 * 1010 / heavy.width(num, 430))
        im = Image.new("L", (cols * ss, rows * ss * 3 // 2)); dr = ImageDraw.Draw(im)
        fx = cw / ss   # px per sample
        f = ImageFont.truetype(str(heavy.path), int(size / fx))
        dr.text((im.width / 2, im.height / 2), num, font=f, fill=255, anchor="mm")
        im = im.resize((cols, rows), Image.BOX)
        groups = [dict(core="", mid="") for _ in range(K)]
        for y in range(rows):
            for x in range(cols):
                v = im.getpixel((x, y))
                g = groups[rnd.randrange(K)]
                pos = f'x="{x * cw + cw // 2}" y="{y * ch + 34}"/>'
                if v > 225: g["core"] += f'<use href="#{"a" if rnd.random() < .8 else "b"}" {pos}'
                elif v > 90: g["mid"] += f'<use href="#{rnd.choice("bc")}" {pos}'
                elif v > 12: g["mid"] += f'<use href="#e" {pos}'
        delay = f"animation-delay:{i * slot:.1f}s"
        out += "".join(f'<g class="s s{i} k{k}" style="{delay}"><g fill="{core}">{g["core"]}</g><g fill="{mid}">{g["mid"]}</g></g>' for k, g in enumerate(groups))
        halo = f'stroke="{t.bg}" stroke-width="16" stroke-linejoin="round" paint-order="stroke"'
        words += f'<g class="w w{i}" style="{delay}">{text(display, name, 600, 268, 92, t.ink, -.035, "middle", halo)}</g>'
        x = 56 + [0, 236, 408, 616, 830, 976][i]
        d = heavy.d(num, x, 552, 44, -.02)
        row += f'<path class="l" style="{delay}" fill="{t.ink}" d="{d}"/>' + text(body, name, x, 590, 23, t.dim)
    dust = "".join(f'<use href="#e" x="{rnd.randrange(cols) * cw + 4}" y="{rnd.randrange(rows) * ch + 34}"/>' for _ in range(260))
    c = f'<defs>{defs}</defs><g fill="{t.faint}">{dust}</g>{out}{words}<path d="M56 484H1144" stroke="{t.line}" stroke-width="1.5"/>{row}'
    return svg(t, W, H, "The work, in numbers", "200+ brand identities, 50+ websites, 1,000+ artworks, around 5,000 deliverables, 12+ years, 6 countries.", css, c)

# ------------------------------------------------------------------ 4. design system

def system(t):
    W, H = 1200, 620
    D = 14
    gx, gy, cw, ch = 520, 56, 208, 254
    on = "#04110c" if t.name == "dark" else "#fff"
    cell = lambda i: (gx + (i % 3) * cw + cw / 2, gy + (i // 3) * ch + ch / 2 + 14)
    line = f'stroke="{t.line}" stroke-width="1.5"'
    grid = f'<rect x="{gx}" y="{gy}" width="{cw * 3}" height="{ch * 2}" fill="none" {line}/><path {line} d="M{gx + cw} {gy}v{ch * 2}M{gx + 2 * cw} {gy}v{ch * 2}M{gx} {gy + ch}h{cw * 3}"/>'
    names = ["toggle", "segmented", "slider", "dial", "dimmer", "rating"]
    # visit order and the moment (in %) the cursor presses each control
    hit = {0: 8, 1: 21, 2: 34, 5: 50, 4: 64, 3: 79}
    back = 96
    off_on = lambda n, h, a, b, d=2: f"@keyframes {n}{{0%,{h}%{{{a}}}{h + d}%,{back}%{{{b}}}{back + 2}%,100%{{{a}}}}}"
    css, s = "", ""
    for i, n in enumerate(names):
        s += text(mono, "ui-" + n, gx + (i % 3) * cw + 18, gy + (i // 3) * ch + 36, 18, t.green)
    anim = lambda cls, extra="": f".{cls}{{{extra};animation:{cls} {D}s {EASE} infinite}}"

    x, y = cell(0)
    s += f'<rect x="{x - 46}" y="{y - 25}" width="92" height="50" rx="25" fill="{t.raise_}" {line}/><rect class="tgb" x="{x - 46}" y="{y - 25}" width="92" height="50" rx="25" fill="{t.green}"/><circle class="tgk" cx="{x - 21}" cy="{y}" r="18" fill="{t.ink}"/>'
    knob_on = "#ffffff"
    css += anim("tgb") + off_on("tgb", hit[0], "opacity:0", "opacity:1") + anim("tgk", f"transform:translateX(42px);fill:{knob_on}") + off_on("tgk", hit[0], f"transform:none;fill:{t.dim}", f"transform:translateX(42px);fill:{knob_on}")

    x, y = cell(1)
    s += f'<rect x="{x - 88}" y="{y - 25}" width="176" height="50" rx="25" fill="{t.raise_}" {line}/><rect class="sgp" x="{x - 84}" y="{y - 21}" width="84" height="42" rx="21" fill="{t.tint}" stroke="{t.green}" stroke-width="1.5"/>'
    s += text(body, "Design", x - 42, y + 7, 21, t.ink, 0, "middle") + text(body, "Code", x + 42, y + 7, 21, t.ink, 0, "middle")
    css += anim("sgp", "transform:translateX(84px)") + off_on("sgp", hit[1], "transform:none", "transform:translateX(84px)", 3)

    x, y = cell(2)
    L = 152
    s += f'<rect x="{x - 76}" y="{y - 3}" width="{L}" height="6" rx="3" fill="{t.line}"/><rect class="slf" x="{x - 76}" y="{y - 3}" width="{L}" height="6" rx="3" fill="{t.green}"/><circle class="slk" cx="{x - 76}" cy="{y}" r="12" fill="{t.bg}" stroke="{t.hi}" stroke-width="4"/>'
    h = hit[2]
    css += f'.slf{{transform-origin:{x - 76}px 0;transform:scaleX(.8);animation:slf {D}s {INOUT} infinite}}.slk{{transform:translateX({L * .8:.0f}px);animation:slk {D}s {INOUT} infinite}}'
    css += off_on("slf", h, "transform:scaleX(.25)", "transform:scaleX(.8)", 7) + off_on("slk", h, f"transform:translateX({L * .25:.0f}px)", f"transform:translateX({L * .8:.0f}px)", 7)

    x, y = cell(3)
    R = 56
    a0, sweep = 135, 270
    pt = lambda a, r: (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)))
    (sx, sy), (ex, ey) = pt(a0, R), pt(a0 + sweep, R)
    arc = f"M{sx:.1f} {sy:.1f}A{R} {R} 0 1 1 {ex:.1f} {ey:.1f}"
    h = hit[3]
    s += f'<path d="{arc}" fill="none" stroke="{t.line}" stroke-width="9"/><path class="dla" pathLength="100" stroke-dasharray="100 200" d="{arc}" fill="none" stroke="{t.green}" stroke-width="9"/><circle cx="{x}" cy="{y}" r="41" fill="{t.raise_}" {line}/><g class="dln"><path d="M{x} {y - 34}v14" stroke="{t.hi}" stroke-width="5" stroke-linecap="round"/></g>'
    css += f'.dla{{stroke-dashoffset:22;animation:dla {D}s {INOUT} infinite}}.dln{{transform-origin:{x}px {y}px;transform:rotate(75.6deg);animation:dln {D}s {INOUT} infinite}}'
    css += off_on("dla", h, "stroke-dashoffset:70", "stroke-dashoffset:22", 7) + off_on("dln", h, "transform:rotate(-54deg)", "transform:rotate(75.6deg)", 7)

    x, y = cell(4)
    h = hit[4]
    s += f'<clipPath id="dm"><rect x="{x - 32}" y="{y - 72}" width="64" height="144" rx="18"/></clipPath><g clip-path="url(#dm)"><rect x="{x - 32}" y="{y - 72}" width="64" height="144" fill="{t.raise_}"/><rect class="dmf" x="{x - 32}" y="{y - 72}" width="64" height="144" fill="{t.green}"/></g><rect x="{x - 32}" y="{y - 72}" width="64" height="144" rx="18" fill="none" {line}/>'
    css += f'.dmf{{transform:translateY(32px);animation:dmf {D}s {INOUT} infinite}}' + off_on("dmf", h, "transform:translateY(106px)", "transform:translateY(32px)", 7)

    x, y = cell(5)
    star = lambda cx: "M" + "L".join(f"{cx + (15 if k % 2 == 0 else 6.6) * math.sin(k * math.pi / 5):.1f} {y - (15 if k % 2 == 0 else 6.6) * math.cos(k * math.pi / 5):.1f}" for k in range(10)) + "Z"
    for k in range(5):
        cx = x + (k - 2) * 36
        s += f'<path d="{star(cx)}" fill="{t.line}"/>'
        s += f'<path class="rt{k}" d="{star(cx)}" fill="{t.green}"/>'
        if k > 1:
            css += f'.rt{k}{{animation:rt{k} {D}s steps(1) infinite}}@keyframes rt{k}{{0%{{opacity:0}}{hit[5] + (k - 2) * .8:.1f}%{{opacity:1}}{back}%,100%{{opacity:0}}}}'

    # one cursor works through the whole kit
    c0, c1, c2, c3, c4, c5 = map(cell, range(6))
    P = [(0, 470, 640), (hit[0] - 1, c0[0] - 16, c0[1] + 4), (hit[0] + 3, c0[0] + 20, c0[1] + 6),
         (hit[1] - 1, c1[0] + 48, c1[1] + 4), (hit[1] + 4, c1[0] + 48, c1[1] + 4),
         (hit[2], c2[0] - 76 + L * .25, c2[1]), (hit[2] + 7, c2[0] - 76 + L * .8, c2[1]),
         (hit[5] - 1, c5[0] + 72, c5[1] + 2), (hit[5] + 4, c5[0] + 72, c5[1] + 2),
         (hit[4], c4[0], c4[1] + 34), (hit[4] + 7, c4[0], c4[1] - 40),
         (hit[3], c3[0] - 32, c3[1] - 20), (hit[3] + 7, c3[0] + 34, c3[1] + 8), (94, 470, 640), (100, 470, 640)]
    css += f'.cu{{transform:translate({c3[0] + 34:.0f}px,{c3[1] + 8:.0f}px);animation:cu {D}s {INOUT} infinite}}@keyframes cu{{' + "".join(f"{q}%{{transform:translate({a:.0f}px,{b:.0f}px)}}" for q, a, b in P) + "}"
    hs = 76
    c = (text(display, "Take the", 52, 126, hs, t.ink, -.035) + text(display, "whole kit.", 52, 204, hs, t.ink, -.035)
         + text(body, "The controls behind artechio.com,", 56, 268, 25, t.ink2) + text(body, "open source under MIT.", 56, 302, 25, t.ink2))
    for i, (k, v) in enumerate([("97", "controls in 8 groups"), ("2", "directions, LTR and RTL"), ("0", "dependencies")]):
        yy = 446 + i * 52
        c += f'<path d="M56 {yy - 36}H464" {line}/>' + text(display, k, 56, yy, 30, t.green) + text(body, v, 122, yy - 1, 25, t.ink)
    c += grid + s + f'<g class="cu">{cursor(t.hi if t.name == "dark" else t.green, "You", on)}</g>'
    return svg(t, W, H, "Artech I/O open source design system", "97 controls in 8 groups, left to right and right to left, no dependencies, MIT licence. A cursor tries a toggle, segmented control, slider, rating, dimmer and dial.", css, c)

# ------------------------------------------------------------------ 5. stack

STACK = [("Design", "Figma, Adobe Creative Cloud"), ("Frontend", "React, React Native, Expo, WordPress, Webflow"), ("Languages", "TypeScript, JavaScript, PHP"),
         ("AI", "Claude, Cursor, Codex"), ("Data", "PostgreSQL, MariaDB, Redis"), ("Infrastructure", "Cloudflare, Hetzner, Docker, Nginx"), ("Tooling", "Node.js, Git, GitHub")]

def stack(t):
    W, step = 1200, 66
    H = 56 + step * len(STACK) + 48
    c = ""
    for i, (k, v) in enumerate(STACK):
        y = 56 + i * step
        c += f'<path d="M56 {y}H1144" stroke="{t.line}" stroke-width="1.5"/>' + text(body, k, 56, y + 43, 25, t.dim) + text(display, v, 300, y + 45, 34, t.ink, -.02)
    c += f'<path d="M56 {56 + step * len(STACK)}H1144" stroke="{t.line}" stroke-width="1.5"/>'
    return svg(t, W, H, "Stack", ". ".join(f"{k}: {v}" for k, v in STACK) + ".", "", c)

if __name__ == "__main__":
    for fn in (intro, team, numbers, system, stack):
        for n, t in THEMES.items():
            p = ROOT / "assets" / f"{fn.__name__}-{n}.svg"
            p.write_text(fn(t))
            print(f"{p.name:20} {p.stat().st_size / 1024:6.0f} KB")
