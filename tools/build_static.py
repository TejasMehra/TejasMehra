"""Build the hero, work and projects art: assets/{hero,work,projects}-{wide,narrow}-{light,dark}.svg"""

import os

from render import Svg, block, cuboid, faces, tab, wrap

ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")
LAYOUTS = {"wide": 840, "narrow": 400}
GAP = 18  # transparent space under each image, so stacked sections breathe

BIO = ("Software engineer building production AI products, scalable backend systems "
       "and customer-facing applications.")
STATS = [("10+", "HACKATHON WINS"), ("10,000+", "DAILY USERS"), ("2.5M+", "BUSINESSES SERVED")]

# ---------------------------------------------------------------- hero


def floor(s, x0, x1, y0, y1, vx):
    """A perspective grid floor between y0 (the horizon) and y1, vanishing at (vx, y0)."""
    lines = []
    depth = y1 - y0
    for k in range(1, 7):
        y = y0 + depth * (k / 6.0) ** 1.7
        lines.append("M%.1f %.1fH%.1f" % (x0, y, x1))
    spread = (x1 - x0) * 1.6
    n = 12
    for k in range(-n, n + 1):
        bx = vx + spread * k / n
        lines.append("M%.1f %.1fL%.1f %.1f" % (vx + (bx - vx) * 0.22, y0 + depth * 0.22, bx, y1))
    s.extra.append('<clipPath id="fl"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (x0, y0, x1 - x0, depth))
    s.raw('<path class="grid" stroke-width="1" clip-path="url(#fl)" d="%s"/>' % "".join(lines))
    s.raw('<line class="rule" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke-width="1.5"/>' % (x0, y0, x1, y0))


def hero(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    pad = 32 if wide else 20
    sh = 7 if wide else 5  # hard shadow depth of the frame
    fw = W - sh - 2
    inner = fw - 2 * pad
    label = ("Tejas Mehra, software engineer. %s 10+ hackathon wins, products used by 10,000+ people daily, "
             "platforms serving 2.5M+ businesses. Next: SDE Intern at Amazon, January 2027." % BIO)

    s = Svg(W, 10, scheme, label)
    body, saved = [], s.body
    s.body = body

    y = 1 + pad + 12
    s.text(f["pixel"], "SOFTWARE ENGINEER", 1 + pad, y, 16, "acc", tracking=0.04)
    if wide:
        s.text(f["mono"], "AI  /  BACKEND  /  PRODUCT", 1 + pad + inner, y - 2, 11.5, "mute", anchor="end", tracking=0.1)

    # The name: wide block capitals, extruded down and to the right.
    depth = 10 if wide else 7
    lines = ["TEJAS MEHRA"] if wide else ["TEJAS", "MEHRA"]
    unit = max(f["block"].width(l, 1, 0.01) for l in lines)
    size = min(86 if wide else 74, (inner - depth - 4) / unit)
    cap = size * 0.70
    lead = cap + depth + 14
    y += 26 + cap
    marks = []
    for i, l in enumerate(lines):
        g, _ = s.glyphs(f["block"], l, 1 + pad - size * 0.02, y + i * lead, size, tracking=0.01)
        marks.append(g)
    s.extrude("name", "".join(marks), depth, front="ink", side="aleft", fcls="pop")
    y += (len(lines) - 1) * lead + depth

    bsize, blead = (18, 26) if wide else (16, 23)
    y += 22 + bsize
    for line in wrap(f["sans"], BIO, bsize, inner if not wide else 600):
        s.text(f["sans"], line, 1 + pad, y, bsize, "ink")
        y += blead
    y -= blead

    # HUD: three counters and what is next, standing on a perspective floor.
    horizon = y + 26
    cols = 4 if wide else 2
    tgap = 14 if wide else 12
    tw = (inner - tgap * (cols - 1) - 4) / cols
    th = 66 if wide else 62
    tiles = list(STATS) + [("AMAZON", "SDE INTERN · JAN 2027" if wide else "JAN 2027")]
    rows = (len(tiles) + cols - 1) // cols
    ty0 = horizon + 22
    fy1 = ty0 + rows * (th + tgap) - tgap + 24
    floor_svg = []
    s.body = floor_svg
    floor(s, 1.75, fw + 0.25, horizon, fy1, 1 + fw / 2)
    s.body = body
    for i, (num, lab) in enumerate(tiles):
        r, c = divmod(i, cols)
        tx = 1 + pad + c * (tw + tgap)
        ty = ty0 + r * (th + tgap)
        nxt = num == "AMAZON"
        block(s, tx, ty, tw, th, depth=4, shadow="aleft" if nxt else "shade")
        s.text(f["head"], num, tx + 14, ty + 36, 22 if wide else 20, "acc" if nxt else "ink")
        s.text(f["mono"], lab, tx + 14, ty + th - 14, 10.5 if wide else 10, "mute", tracking=0.06)
        if nxt:
            s.text(f["monom"], "NEXT", tx + tw - 12, ty + 19, 10.5 if wide else 10, "acc", anchor="end", tracking=0.1)
    H = int(fy1 + 1)

    s.body = saved
    s.raw('<path class="shade" d="M%.1f %.1fh%dv%.1fh%.1fv%dh%.1fz"/>' % (1 + fw, 1 + sh, sh, H - 1, -fw, -sh, fw - sh))
    s.raw('<rect class="bgf" x="1" y="1" width="%.1f" height="%.1f"/>' % (fw, H - 1))
    s.body.extend(floor_svg)
    s.body.extend(body)
    s.raw('<rect class="line" x="1" y="1" width="%.1f" height="%.1f" stroke-width="2"/>' % (fw, H - 1))
    s.h = H + sh + GAP
    # One animation: the name starts flat and rises out of the page in 1 px steps, once. The resting state
    # is the final state, and nothing moves for readers who ask for reduced motion.
    s.css = ("@media (prefers-reduced-motion: no-preference){"
             ".pop{animation:pop .9s steps(%d,end) .3s both}"
             "@keyframes pop{from{transform:translate(%dpx,%dpx)}}}" % (depth, depth, depth))
    return s.render()


# ---------------------------------------------------------------- work: three levels and the trophies

LEVELS = [
    dict(n=3, name="Amazon", role="SDE Intern", when="JAN 2027", next=True, meta=[]),
    dict(n=2, name="Swipe (YC S21)", role="SDE Intern", when="MAY – JUL 2026",
         meta=["Built a production MCP server exposing 25+ ERP tools to AI agents: OAuth2 PKCE, JSON-RPC, Redis.",
               "Cut product search latency 95%, to under 30 ms."]),
    dict(n=1, name="BillCut", role="AI & Backend Intern", when="DEC 2025 – MAY 2026",
         meta=["Backend and LLM workflows for BillGPT, serving 10,000+ daily users."]),
]
TROPHIES = [
    ("Lerno.ai", "1st of 5,000+ teams, Google CodeClash 2.0."),
    ("WaveWatch", "Winner, Smart India Hackathon."),
    ("Prognos AI", "Patent granted, No. 202511021587."),
]


def stairs(s, f, cx, cy, q, dz):
    """Three isometric steps on a floor plate, one per level, rising to a flag on the next one.

    cx, cy: centre of the drawing; q: screen pixels per unit along each ground axis; dz: rise per step.
    """
    L, W = 1.0, 1.5  # a step is W deep (u) and L long (v); steps run back along v, rising as they go
    m, t = 0.5, 10  # floor plate margin around the steps, and its thickness
    u0, u1, v0, v1 = -m, W + m, -m, 3 * L + m
    # centre the whole drawing on (cx, cy): its extent is known from the corners and the flag
    flag_h = 64
    top = min((u0 + v0) * q / 2, (W / 2 + L / 2) * q / 2 - 3 * dz - flag_h, -3 * dz)
    bottom = (u1 + v1) * q / 2 + t
    ox = cx - (u0 - v1 + u1 - v0) * q / 2
    oy = cy - (top + bottom) / 2

    def P(u, v, z):
        return (ox + (u - v) * q, oy + (u + v) * q / 2 - z)

    def poly(cls, pts):
        s.raw('<path class="%s" d="M%s z"/>' % (cls, "L".join("%.1f %.1f" % P(*p) for p in pts)))

    def edge(pts):
        s.raw('<path class="line" stroke-width="1.25" stroke-linejoin="round" d="M%s z"/>'
              % "L".join("%.1f %.1f" % P(*p) for p in pts))

    def box(ua, ub, va, vb, za, zb, cls):
        t_, l_, r_ = cls
        left = [(ua, vb, zb), (ub, vb, zb), (ub, vb, za), (ua, vb, za)]
        right = [(ub, va, zb), (ub, vb, zb), (ub, vb, za), (ub, va, za)]
        top_ = [(ua, va, zb), (ub, va, zb), (ub, vb, zb), (ua, vb, zb)]
        for c, pts in ((l_, left), (r_, right), (t_, top_)):
            poly(c, pts)
        for pts in (left, right, top_):
            edge(pts)

    # the floor: a slab with a tile grid on it
    box(u0, u1, v0, v1, -t / q * 2, 0, ("top", "left", "right"))
    grid = []
    for k in range(0, int(u1) + 1):
        a, b = P(k, v0, 0), P(k, v1, 0)
        grid.append("M%.1f %.1fL%.1f %.1f" % (a + b))
    for k in range(0, int(v1) + 1):
        a, b = P(u0, k, 0), P(u1, k, 0)
        grid.append("M%.1f %.1fL%.1f %.1f" % (a + b))
    s.raw('<path class="grid" stroke-width="1" d="%s"/>' % "".join(grid))

    # the steps, farthest (highest) first; the last one is the level that is next
    for n in (3, 2, 1):
        nxt = n == 3
        va = (3 - n) * L
        box(0, W, va, va + L, 0, n * dz, ("atop", "aleft", "aright") if nxt else ("top", "left", "right"))
        # the level number, painted on the riser that faces us
        size = 18
        g, _ = s.glyphs(f["pixel"], str(n), 0, 0, size, anchor="middle")
        ex, ey = P(W / 2, va + L, (n - 1) * dz + dz / 2 - size * 0.7 / 2)
        s.raw('<g class="%s" transform="matrix(1 .5 0 1 %.2f %.2f)">%s</g>' % ("bgf" if nxt else "ink", ex, ey, g))

    # a flag on the next level
    fx, fy = P(W / 2, L / 2, 3 * dz)
    s.raw('<ellipse class="shade" cx="%.1f" cy="%.1f" rx="9" ry="4.5" opacity=".28"/>' % (fx, fy))
    s.raw('<path class="line" stroke-width="2" stroke-linecap="round" d="M%.1f %.1fV%.1f"/>' % (fx, fy, fy - flag_h))
    ty = fy - flag_h
    s.raw('<path class="atop" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fz"/>' % (fx, ty, fx + 34, ty + 10, fx, ty + 20))
    s.raw('<path class="aright" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fz"/>' % (fx, ty + 10, fx + 34, ty + 10, fx, ty + 20))
    s.raw('<path class="line" stroke-width="1.25" stroke-linejoin="round" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fz"/>'
          % (fx, ty, fx + 34, ty + 10, fx, ty + 20))
    s.raw('<circle class="ink" cx="%.1f" cy="%.1f" r="2.6"/>' % (fx, ty - 1))


def work(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    label = ("Work, drawn as three levels. Level 1: BillCut, AI and Backend Intern, Dec 2025 to May 2026: backend "
             "and LLM workflows for BillGPT, 10,000+ daily users. Level 2: Swipe (YC S21), SDE Intern, May to Jul "
             "2026: production MCP server exposing 25+ ERP tools to AI agents, product search latency cut 95% to "
             "under 30 ms. Level 3, next: Amazon, SDE Intern, Jan 2027. Achievements, 10+ hackathon wins: Lerno.ai, "
             "1st of 5,000+ teams at Google CodeClash 2.0; WaveWatch, winner of Smart India Hackathon; Prognos AI, "
             "patent granted.")
    s = Svg(W, 10, scheme, label)
    right_w = W - 6
    y = tab(s, f, 0, 0, "WORK", 16, "LEVEL SELECT", right_w)

    if wide:
        art_w = 300
        stairs(s, f, art_w / 2 + 4, y + 172, 42, 32)
        text_x = art_w + 40
    else:
        stairs(s, f, W / 2, y + 141, 40, 30)
        text_x = 0
        y += 282
    text_w = right_w - text_x

    ly = y + 38
    for lv in LEVELS:
        nxt = lv.get("next")
        s.text(f["monom"] if nxt else f["mono"], "LVL %d  ·  %s%s" % (lv["n"], lv["when"], "  ·  NEXT" if nxt else ""),
               text_x, ly, 11.5, "acc" if nxt else "mute", tracking=0.08)
        ly += 27
        w = s.text(f["head"], lv["name"], text_x, ly, 21 if wide else 19, "ink")
        s.text(f["sans"], lv["role"], text_x + w + 10, ly, 15, "mute")
        ly += 8
        for para in lv["meta"]:
            for line in wrap(f["sans"], para, 14.5, text_w):
                ly += 21
                s.text(f["sans"], line, text_x, ly, 14.5, "ink")
        ly += 34
    y = max(ly, y + 300 if wide else 0) - 6

    y = tab(s, f, 0, y, "ACHIEVEMENTS", 16, "10+ HACKATHON WINS", right_w) + 22
    cols = 3 if wide else 1
    gap = 16
    cw = (right_w - gap * (cols - 1)) / cols
    ch = 92 if wide else 74
    for i, (name, detail) in enumerate(TROPHIES):
        r, c = divmod(i, cols)
        x = c * (cw + gap)
        ty = y + r * (ch + gap)
        block(s, x, ty, cw, ch, depth=5)
        cuboid(s, x + 26, ty + 40 if wide else ty + 44, 11, 14, ("atop", "aleft", "aright"))
        s.text(f["head"], name, x + 50, ty + 34 if wide else ty + 31, 17, "ink")
        for k, line in enumerate(wrap(f["sans"], detail, 13.5, cw - 64)):
            s.text(f["sans"], line, x + 50, (ty + 56 if wide else ty + 53) + k * 19, 13.5, "mute")
    rows = (len(TROPHIES) + cols - 1) // cols
    s.h = int(y + rows * (ch + gap) - gap + 5 + GAP)
    return s.render()


# ---------------------------------------------------------------- projects: the four pinned repositories

PROJECTS = [
    dict(name="Blastoise", lang="PYTHON",
         desc="Reads your Postgres migration and your live database, and tells you what it will lock, "
              "for how long, and if it can be undone, before you run it.",
         foot="$ pip install pgblastoise"),
    dict(name="RustRush", lang="GO",
         desc="Benchmarks a Go, Python or Node.js hot path against a Rust rewrite. Checks the outputs match "
              "first, then tells you whether the rewrite is worth it.",
         foot="$ go run ./cmd/rustrush demo"),
    dict(name="Lerno", lang="TYPESCRIPT",
         desc="An AI learning platform that turns a concept into a visual explanation. "
              "1st of 5,000+ teams at Google CodeClash 2.0.",
         foot="Node.js · FastAPI"),
    dict(name="GradeX", lang="JAVASCRIPT",
         desc="An exam portal that grades written answers against the teacher's model answer with an LLM, "
              "and flags copied answers by n-gram overlap.",
         foot="Flask · Firebase · spaCy"),
]


def projects(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    label = "Projects. " + " ".join("%s (%s): %s" % (p["name"], p["lang"].title(), p["desc"]) for p in PROJECTS)
    s = Svg(W, 10, scheme, label)
    right_w = W - 7
    y = tab(s, f, 0, 0, "PROJECTS", 16, "PINNED", right_w) + 22
    cols = 2 if wide else 1
    gap = 18
    cw = (right_w - gap * (cols - 1)) / cols
    cp = 20
    dsize, dlead = 14.5, 21
    cards = [(p, wrap(f["sans"], p["desc"], dsize, cw - 2 * cp)) for p in PROJECTS]
    n = 0
    for i in range(0, len(cards), cols):
        row = cards[i:i + cols]
        nl = max(len(l) for _, l in row)
        ch = cp + 10 + 34 + nl * dlead + 22 + 22 + cp - 4
        for c, (p, lines) in enumerate(row):
            n += 1
            x = c * (cw + gap)
            block(s, x, y, cw, ch, depth=6)
            yy = y + cp + 8
            s.text(f["pixel"], "%02d" % n, x + cp, yy + 2, 16, "acc")
            s.text(f["mono"], p["lang"], x + cw - cp, yy, 11, "mute", anchor="end", tracking=0.1)
            yy += 34
            s.text(f["head"], p["name"], x + cp, yy, 24, "ink")
            for line in lines:
                yy += dlead
                s.text(f["sans"], line, x + cp, yy + 4, dsize, "ink")
            fy = y + ch - cp
            s.raw('<line class="rule" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke-dasharray="2 3"/>'
                  % (x + cp, fy - 22.5, x + cw - cp, fy - 22.5))
            s.text(f["mono"], p["foot"], x + cp, fy, 12, "mute")
        y += ch + gap
    s.h = int(y - gap + 6 + GAP)
    return s.render()


def main():
    os.makedirs(ASSETS, exist_ok=True)
    for name, fn in (("hero", hero), ("work", work), ("projects", projects)):
        for layout in LAYOUTS:
            for scheme in ("light", "dark"):
                path = os.path.join(ASSETS, "%s-%s-%s.svg" % (name, layout, scheme))
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(fn(layout, scheme))
                print("%-36s %6.1f KB" % (os.path.basename(path), os.path.getsize(path) / 1024))


if __name__ == "__main__":
    main()
