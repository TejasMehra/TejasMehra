"""Build the hero, work graph and projects board: assets/{hero,work,projects}-{wide,narrow}-{light,dark}.svg"""

import os

from render import Svg, faces, header, panel, wrap

ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")
LAYOUTS = {"wide": 840, "narrow": 400}
EASE = "cubic-bezier(.2,.7,.1,1)"
GAP = 14  # transparent space under each panel, so stacked panels don't touch

TAGLINE = ("Backends that answer in 30 ms, AI agents with real tools, "
           "and a habit of fixing bugs in other people's repos.")

# ---------------------------------------------------------------- hero


def hero(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    pad = 36 if wide else 20
    inner = W - 2 * pad
    label = "Tejas Mehra. %s Path so far: BillCut, Swipe (YC S21), upstream pull requests. Next: SDE Intern at Amazon, January 2027." % TAGLINE
    mono = 12.5 if wide else 11
    track = 0.09 if wide else 0.07

    name_size = 128 if wide else 84
    lead = name_size * 0.98
    tag_size = 23 if wide else 18.5
    tag_lead = tag_size * 1.32

    y = pad + 18  # prompt line
    prompt_y = y
    y += 26 + name_size * 0.72
    name_y = [y] if wide else [y, y + lead]
    y = name_y[-1] + name_size * 0.30 + 30
    tag_lines = wrap(f["italic"], TAGLINE, tag_size, inner if not wide else 700)
    tag_y = []
    for _ in tag_lines:
        tag_y.append(y)
        y += tag_lead
    ruler_y = y - tag_lead + 50

    next_parts = ["AMAZON", "SDE INTERN", "JAN 2027"]
    next_text = "  ·  ".join(next_parts)
    nt = f["mono"].width(next_text, mono, track)
    nw = f["monom"].width("NEXT", mono, track)
    marker_x = pad + inner - nt - 14 - nw
    if not wide:
        marker_x = pad + inner - 40
    label_y = ruler_y + 30
    next_y = label_y if wide else label_y + 21
    H = int(next_y + pad - 2)

    s = Svg(W, H, scheme, label)
    s.css = (
        ".tick{stroke:%s}.tickm{stroke:%s}.outline{fill:none;stroke:%s}"
        "@media (prefers-reduced-motion: no-preference){"
        ".prog{transform-origin:%dpx 0;animation:grow 2.4s %s .2s both}"
        ".mk{animation:slide 2.4s %s .2s both}"
        "@keyframes grow{from{transform:scaleX(0)}}"
        "@keyframes slide{from{transform:translateX(-%dpx)}}}"
    ) % (s.p["grid"], s.p["mute"], s.p["acc"], pad, EASE, EASE, marker_x - pad)
    panel(s, 0.5, 0.5, W - 1, H - 1, r=18, glow=(0.92, 0.05), glow_r=0.6)
    s.h = H + GAP

    # prompt line
    w = s.text(f["monom"], "$", pad, prompt_y, mono, "acc")
    s.text(f["mono"], "whoami", pad + w + 9, prompt_y, mono, "mute", tracking=0.02)

    # name: first name solid, last name as an accent outline
    d = f["display"]
    scale = name_size / d.upem
    stroke = 'stroke-width="%.1f"' % (1.7 / scale)
    x0 = pad - name_size * 0.035
    if wide:
        tw = s.text(d, "Tejas", x0, name_y[0], name_size, "ink")
        s.text(d, "Mehra", x0 + tw + name_size * 0.24, name_y[0], name_size, "outline", attrs=stroke)
    else:
        s.text(d, "Tejas", x0, name_y[0], name_size, "ink")
        s.text(d, "Mehra", x0, name_y[1], name_size, "outline", attrs=stroke)

    for line, yy in zip(tag_lines, tag_y):
        s.text(f["italic"], line, pad, yy, tag_size, "ink")

    # ruler: a hairline with ticks; the accent bar runs from the start to "next" once, then rests.
    ticks = []
    for i in range(0, inner + 1, 8):
        major = i % 40 == 0
        h = 7 if major else 3
        xx = pad + i
        ticks.append('<line class="%s" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % ("tickm" if major else "tick", xx + .5, ruler_y - h, xx + .5, ruler_y))
    s.raw('<g stroke-width="1">%s</g>' % "".join(ticks))
    s.raw('<line class="rule" x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke-width="1"/>' % (pad, ruler_y + .5, pad + inner, ruler_y + .5))
    s.raw('<line class="ruleacc prog" x1="%d" y1="%.1f" x2="%.1f" y2="%.1f" stroke-width="3" stroke-linecap="round"/>' % (pad, ruler_y + .5, marker_x, ruler_y + .5))
    s.raw('<g class="mk"><circle class="ruleacc" cx="%.1f" cy="%.1f" r="8" stroke-width="1.5" opacity=".45"/>'
          '<circle class="dot" cx="%.1f" cy="%.1f" r="4.5"/></g>' % (marker_x, ruler_y + .5, marker_x, ruler_y + .5))

    path = "BILLCUT  →  SWIPE (YC S21)  →  UPSTREAM"
    s.text(f["mono"], path, pad, label_y, mono, "mute", tracking=track)
    if wide:
        s.text(f["monom"], "NEXT", marker_x, next_y, mono, "acc", tracking=track)
        s.text(f["mono"], next_text, pad + inner, next_y, mono, "ink", anchor="end", tracking=track)
    else:
        s.text(f["monom"], "NEXT", pad, next_y, mono, "acc", tracking=track)
        s.text(f["mono"], next_text, pad + nw + 12, next_y, mono, "ink", tracking=track)
    return s.render()


# ---------------------------------------------------------------- work graph

ROWS = [
    dict(lane=0, when="Jan 2027", title="Amazon", tag="HEAD → main", meta=["SDE Intern."], node="head"),
    dict(lane=1, when="Dec 2026", title="Upstream pull requests", tag="upstream",
         meta=["Apache Iceberg, Jenkins, AWS SDK for Java v2, Microsoft java-debug. Ledger below."]),
    dict(lane=0, when="May – Jul 2026", title="Swipe (YC S21)",
         meta=["SDE Intern. Built a production MCP server exposing 25+ ERP tools to AI agents: "
               "OAuth2 PKCE, JSON-RPC, Redis.", "Cut product search latency 95%, to under 30 ms."]),
    dict(lane=0, when="Dec 2025 – Feb 2026", title="BillCut",
         meta=["AI & Backend Intern. Backend and LLM workflows for BillGPT, serving 10,000+ daily users."]),
    dict(lane=2, when="", title="Lerno.ai", tag="hackathons · 10+ wins",
         meta=["Google CodeClash 2.0, 1st of 5,000+ teams."]),
    dict(lane=2, when="", title="WaveWatch", meta=["Smart India Hackathon, winner."]),
    dict(lane=2, when="", title="Prognos AI", meta=["Patent granted, No. 202511021587."]),
]


def work(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    pad = 36 if wide else 20
    label = ("Work, drawn as a commit graph. BillCut, AI and Backend Intern, Dec 2025 to Feb 2026: backend and LLM "
             "workflows for BillGPT, 10,000+ daily users. Swipe (YC S21), SDE Intern, May to Jul 2026: production MCP "
             "server exposing 25+ ERP tools to AI agents, product search latency cut 95% to under 30 ms. Upstream pull "
             "requests from Dec 2026 to Apache Iceberg, Jenkins, AWS SDK for Java v2 and Microsoft java-debug. "
             "Next, at HEAD: Amazon, SDE Intern, Jan 2027. On a side branch, 10+ hackathon wins: Lerno.ai, "
             "1st of 5,000+ teams at Google CodeClash 2.0; WaveWatch, Smart India Hackathon winner; Prognos AI, "
             "patent granted.")
    title_size, meta_size, date_size = (19, 12.5, 12) if wide else (17, 11.5, 11)
    lane_gap = 24 if wide else 18
    lane_x0 = pad + 184 if wide else pad + 10
    text_x = lane_x0 + 2 * lane_gap + (34 if wide else 22)
    text_w = W - pad - text_x
    meta_lead = 19 if wide else 17
    hsize = 12.5 if wide else 11
    top = pad + 14

    s = Svg(W, 10, scheme, label)
    s.css = ".lane{stroke:%s;fill:none}.lane2{stroke:%s;fill:none}" % (s.p["mute"], s.p["acc"])
    body = []  # drawn after the panel
    s.body, saved = body, s.body

    y = top + 64
    nodes = []
    for r in ROWS:
        if not wide and r["when"]:
            s.text(f["mono"], r["when"].upper(), text_x, y, date_size, "mute", tracking=0.06)
            y += 22
        ty = y
        tw = s.text(f["serifm"], r["title"], text_x, ty, title_size, "ink")
        if r.get("tag"):
            head = r.get("node") == "head"
            tag = r["tag"]
            tag_face = f["monom"] if head else f["mono"]
            tag_w = tag_face.width(tag, meta_size - 1, 0.04) + 16
            tx = text_x + tw + 12
            tyy = ty
            if tx + tag_w > W - pad:
                y += meta_lead + 4
                tx, tyy = text_x, y
            # a small rounded chip, like a git ref
            s.raw('<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="19" rx="9.5" stroke-width="1"/>'
                  % ("ruleacc" if head else "rule", tx, tyy - 14, tag_w))
            s.text(tag_face, tag, tx + 8, tyy - 0.5, meta_size - 1, "acc" if head else "mute", tracking=0.04)
        if wide and r["when"]:
            s.text(f["mono"], r["when"].upper(), lane_x0 - 28, ty, date_size, "mute", anchor="end", tracking=0.04)
        y += meta_lead + 4
        for para in r["meta"]:
            for line in wrap(f["mono"], para, meta_size, text_w):
                s.text(f["mono"], line, text_x, y, meta_size, "mute")
                y += meta_lead
        nodes.append((r, lane_x0 + r["lane"] * lane_gap, ty - title_size * 0.30))
        y += 26 if wide else 22
    H = int(y - (26 if wide else 22) + pad - 4)
    s.h = H

    pos = {i: (x, cy) for i, (_, x, cy) in enumerate(nodes)}
    mx, ux, hx = lane_x0, lane_x0 + lane_gap, lane_x0 + 2 * lane_gap
    lane_top = top + 30
    edges = []
    # main: BillCut -> Swipe -> Amazon
    edges.append('<path class="lane" d="M%d %.1fV%.1f"/>' % (mx, pos[3][1], pos[0][1]))
    # upstream forks from main after Swipe and is still going
    fork = pos[2][1] - 16
    bend = fork - 22
    edges.append('<path class="lane2" d="M%d %.1fC%d %.1f %d %.1f %d %.1fV%.1f"/>'
                 % (mx, fork, mx, bend + 4, ux, fork - 2, ux, bend, pos[1][1]))
    edges.append('<path class="lane2" stroke-dasharray="3 4" d="M%d %.1fV%.1f"/>' % (ux, pos[1][1], lane_top))
    # hackathons: a side branch that runs the whole length
    edges.append('<path class="lane" d="M%d %.1fV%.1f"/>' % (hx, pos[6][1], pos[4][1]))
    edges.append('<path class="lane" stroke-dasharray="3 4" d="M%d %.1fV%.1f"/>' % (hx, pos[4][1], lane_top))
    graph = ['<g stroke-width="1.75">%s</g>' % "".join(edges)]
    for r, x, cy in nodes:
        kind = r.get("node", "commit")
        if kind == "head":
            graph.append('<circle cx="%d" cy="%.1f" r="22" fill="url(#halo)"/>' % (x, cy))
            graph.append('<circle class="ruleacc" cx="%d" cy="%.1f" r="10" stroke-width="1.5"/>' % (x, cy))
            graph.append('<circle class="dot" cx="%d" cy="%.1f" r="5.5"/>' % (x, cy))
        elif r["lane"] == 1:
            graph.append('<circle class="dot" cx="%d" cy="%.1f" r="5"/>' % (x, cy))
        else:
            graph.append('<circle class="hollow" cx="%d" cy="%.1f" r="%s" stroke-width="1.75"/>' % (x, cy, "5" if r["lane"] == 0 else "4.5"))
    s.extra.append('<radialGradient id="halo"><stop offset="0" stop-color="%s" stop-opacity=".45"/>'
                   '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (s.p["acc"], s.p["acc"]))

    s.body = saved
    panel(s, 0.5, 0.5, W - 1, H - 1, glow=(0.06, 0.0), glow_r=0.45)
    s.h = H + GAP
    header(s, f, pad, top, W - 2 * pad, "WORK", "git log --graph", hsize)
    s.raw('<line class="edge" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (pad, top + 16.5, W - pad, top + 16.5))
    s.body.extend(graph)
    s.body.extend(body)
    return s.render()


# ---------------------------------------------------------------- projects (the four pinned repositories)

PROJECTS = [
    dict(name="Blastoise", lang="PYTHON",
         desc="Reads your Postgres migration and your live database, and tells you what it will lock, "
              "for how long, and if it can be undone, before you run it.",
         foot="$ pip install pgblastoise"),
    dict(name="RustRush", lang="GO",
         desc="Benchmarks a Go, Python or Node.js hot path against a Rust rewrite. Checks the outputs match "
              "first, then tells you whether the rewrite is worth it.",
         foot="paired runs · p50 / p95 / p99"),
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
    pad = 36 if wide else 20
    hsize = 12.5 if wide else 11
    top = pad + 14
    label = "Projects. " + " ".join("%s (%s): %s" % (p["name"], p["lang"].title(), p["desc"]) for p in PROJECTS)
    cols = 2 if wide else 1
    gap = 16
    cw = (W - 2 * pad - gap * (cols - 1)) / cols
    cpad = 22 if wide else 18
    name_size = 30 if wide else 27
    desc_size, desc_lead = (15.5, 21.5) if wide else (15, 20.5)
    mono = 11.5 if wide else 11

    s = Svg(W, 10, scheme, label)
    cards = []
    for p in PROJECTS:
        lines = wrap(f["serif"], p["desc"], desc_size, cw - 2 * cpad)
        cards.append((p, lines))
    rows = [cards[i:i + cols] for i in range(0, len(cards), cols)]

    body, saved = [], s.body
    s.body = body
    y = top + 34
    n = 0
    for row in rows:
        max_lines = max(len(l) for _, l in row)
        ch = cpad + 14 + 18 + name_size * 0.75 + 14 + max_lines * desc_lead + 18 + 26 + cpad - 8
        for c, (p, lines) in enumerate(row):
            n += 1
            x = pad + c * (cw + gap)
            s.raw('<rect class="card" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="12" stroke-width="1"/>' % (x + .5, y + .5, cw - 1, ch - 1))
            yy = y + cpad + 10
            s.text(f["monom"], "%02d" % n, x + cpad, yy, mono, "acc", tracking=0.08)
            s.text(f["mono"], p["lang"], x + cw - cpad, yy, mono, "mute", anchor="end", tracking=0.1)
            yy += 18 + name_size * 0.75
            s.text(f["display"], p["name"], x + cpad - 1, yy, name_size, "ink")
            yy += 14 + desc_lead * 0.8
            for line in lines:
                s.text(f["serif"], line, x + cpad, yy, desc_size, "ink")
                yy += desc_lead
            fy = y + ch - cpad - 2
            s.raw('<line class="edge" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x + cpad, fy - 22.5, x + cw - cpad, fy - 22.5))
            s.text(f["mono"], p["foot"], x + cpad, fy, mono, "mute")
        y += ch + gap
    H = int(y - gap + pad - 8)
    s.h = H
    s.body = saved
    panel(s, 0.5, 0.5, W - 1, H - 1, glow=(0.95, 1.0), glow_r=0.5)
    s.h = H + GAP
    header(s, f, pad, top, W - 2 * pad, "PROJECTS", "pinned", hsize)
    s.raw('<line class="edge" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (pad, top + 16.5, W - pad, top + 16.5))
    s.body.extend(body)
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
