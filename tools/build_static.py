"""Build the hero and the work graph: assets/{hero,work}-{wide,narrow}-{light,dark}.svg"""

import os

from render import Svg, faces, wrap

ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")
LAYOUTS = {"wide": 840, "narrow": 400}
EASE = "cubic-bezier(.2,.7,.1,1)"

# ---------------------------------------------------------------- hero


def hero(layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    label = ("Tejas Mehra. Delhi. B.Tech CS (AI & ML), Manipal University Jaipur, graduating July 2027. "
             "Next: SDE Intern at Amazon, January 2027.")
    over_size, over_track = (12.5, 0.09) if wide else (11.5, 0.08)
    over = ["DELHI", "B.TECH CS (AI & ML), MANIPAL UNIVERSITY JAIPUR", "GRADUATING JULY 2027"]
    if wide:
        over_lines = ["   ·   ".join(over)]
    else:
        over_lines = [over[0] + "   ·   " + over[2], over[1]]

    name_size = 112 if wide else 84
    name_lines = ["Tejas Mehra"] if wide else ["Tejas", "Mehra"]
    lead = name_size * 1.0  # the j descender needs to clear the M below it

    y = 30
    over_y = []
    for _ in over_lines:
        over_y.append(y)
        y += 19
    y += -19 + 24 + name_size * 0.74  # clear the ascenders of the name from the overline
    name_y = []
    for _ in name_lines:
        name_y.append(y)
        y += lead
    ruler_y = name_y[-1] + name_size * 0.34 + 10  # below the j descender

    next_text = "AMAZON, SDE INTERN, JAN 2027"
    nt = f["mono"].width(next_text, over_size, over_track)
    nw = f["monom"].width("NEXT", over_size, over_track)
    gap = 14
    marker_x = W - nt - gap - nw
    travel = marker_x - 1
    label_y = ruler_y + 30
    next_y = label_y if wide else label_y + 22
    H = int(next_y + 8)

    s = Svg(W, H, scheme, label)
    # One animation: the accent bar runs along the ruler to "next" and stops. 2.6 s in total, plays once,
    # and only when the reader has not asked for reduced motion. The resting state is the final state.
    s.css = (
        ".tick{stroke:%s}.tickm{stroke:%s}"
        "@media (prefers-reduced-motion: no-preference){"
        ".prog{transform-origin:0 0;animation:grow 2.4s %s .2s both}"
        ".mk{animation:slide 2.4s %s .2s both}"
        "@keyframes grow{from{transform:scaleX(0)}}"
        "@keyframes slide{from{transform:translateX(-%dpx)}}}"
    ) % (s.p["rule"], s.p["mute"], EASE, EASE, travel)

    for line, yy in zip(over_lines, over_y):
        s.text(f["mono"], line, 0, yy, over_size, "mute", tracking=over_track)
    for line, yy in zip(name_lines, name_y):
        s.text(f["display"], line, -name_size * 0.035, yy, name_size, "ink")

    # Ruler: a hairline with a tick every 10 px, a longer one every 50.
    ticks = []
    for i in range(0, W + 1, 10):
        h = 7 if i % 50 == 0 else 3
        cls = "tickm" if i % 50 == 0 else "tick"
        ticks.append('<line class="%s" x1="%d.5" y1="%.1f" x2="%d.5" y2="%.1f"/>' % (cls, min(i, W - 1), ruler_y - h, min(i, W - 1), ruler_y))
    s.raw('<g stroke-width="1">%s</g>' % "".join(ticks))
    s.raw('<line class="rule" x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke-width="1"/>' % (ruler_y + .5, W, ruler_y + .5))
    s.raw('<line class="ruleacc prog" x1="0" y1="%.1f" x2="%.1f" y2="%.1f" stroke-width="3"/>' % (ruler_y + .5, marker_x, ruler_y + .5))
    s.raw('<g class="mk"><path class="dot" d="M%.1f %.1fl-5.5 -9h11z"/></g>' % (marker_x, ruler_y - 1))

    s.text(f["mono"], "BILLCUT  ·  SWIPE (YC S21)", 0, label_y, over_size, "mute", tracking=over_track)
    s.text(f["monom"], "NEXT", marker_x, next_y, over_size, "acc", tracking=over_track)
    s.text(f["mono"], next_text, W, next_y, over_size, "ink", anchor="end", tracking=over_track)
    return s.render()


# ---------------------------------------------------------------- work graph

ROWS = [
    dict(lane=0, when="Jul 2027", title="B.Tech CS (AI & ML)", meta=["Manipal University Jaipur"], node="future"),
    dict(lane=0, when="Jan 2027", title="Amazon", tag="HEAD → main", meta=["SDE Intern"], node="head"),
    dict(lane=1, when="Dec 2026", title="Upstream pull requests", tag="upstream · ledger below",
         meta=["Apache Iceberg, Jenkins, AWS SDK for Java v2, Microsoft java-debug."]),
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
    label = ("Work, drawn as a commit graph. BillCut, AI and Backend Intern, Dec 2025 to Feb 2026: backend and LLM "
             "workflows for BillGPT, 10,000+ daily users. Swipe (YC S21), SDE Intern, May to Jul 2026: production MCP "
             "server exposing 25+ ERP tools to AI agents, product search latency cut 95% to under 30 ms. Upstream pull "
             "requests from Dec 2026 to Apache Iceberg, Jenkins, AWS SDK for Java v2 and Microsoft java-debug. "
             "Next: Amazon, SDE Intern, Jan 2027. Graduating Jul 2027. On a side branch, 10+ hackathon wins: Lerno.ai, "
             "1st of 5,000+ teams at Google CodeClash 2.0; WaveWatch, Smart India Hackathon winner; Prognos AI, "
             "patent granted.")
    title_size, meta_size, date_size = (18, 12.5, 12.5) if wide else (17, 11.5, 11)
    lane_gap = 24 if wide else 18
    lane_x0 = 206 if wide else 9
    text_x = lane_x0 + 2 * lane_gap + (34 if wide else 24)
    text_w = W - text_x
    meta_lead = 19 if wide else 17

    s = Svg(W, 10, scheme, label)
    s.css = ".lane{stroke:%s;fill:none}" % s.p["mute"]

    # header
    s.text(f["monom"], "WORK", 0, 20, 12.5 if wide else 11.5, "ink", tracking=0.12)
    s.text(f["mono"], "git log --graph", W, 20, 12.5 if wide else 11.5, "mute", anchor="end", tracking=0.02)
    s.raw('<line class="rule" x1="0" y1="34.5" x2="%d" y2="34.5"/>' % W)

    y = 70
    nodes = []
    for r in ROWS:
        top = y
        if not wide and r["when"]:
            s.text(f["mono"], r["when"].upper(), text_x, y, date_size, "mute", tracking=0.06)
            y += 22
        ty = y
        tw = s.text(f["serifm"], r["title"], text_x, ty, title_size, "ink")
        if r.get("tag"):
            tag = "(" + r["tag"] + ")"
            tag_cls = "acc" if r.get("node") == "head" else "mute"
            tag_face = f["monom"] if r.get("node") == "head" else f["mono"]
            if tw + 12 + tag_face.width(tag, meta_size) <= text_w:
                s.text(tag_face, tag, text_x + tw + 12, ty, meta_size, tag_cls)
            else:
                y += meta_lead
                s.text(tag_face, tag, text_x, y, meta_size, tag_cls)
        if wide and r["when"]:
            s.text(f["mono"], r["when"].upper(), lane_x0 - 26, ty, date_size, "mute", anchor="end", tracking=0.04)
        y += meta_lead + 3
        for para in r["meta"]:
            for line in wrap(f["mono"], para, meta_size, text_w):
                s.text(f["mono"], line, text_x, y, meta_size, "mute")
                y += meta_lead
        nodes.append((r, lane_x0 + r["lane"] * lane_gap, ty - title_size * 0.30))
        y += 24 if wide else 22
    H = int(y - (24 if wide else 22) + 6)
    s.h = H

    pos = {i: (x, cy) for i, (_, x, cy) in enumerate(nodes)}
    mx = lane_x0
    ux = lane_x0 + lane_gap
    hx = lane_x0 + 2 * lane_gap
    edges = []
    # main: BillCut -> Swipe -> Amazon solid, Amazon -> graduation dashed
    edges.append('<path class="lane" d="M%d %.1fV%.1f"/>' % (mx, pos[4][1], pos[1][1]))
    edges.append('<path class="lane" stroke-dasharray="3 4" d="M%d %.1fV%.1f"/>' % (mx, pos[1][1], pos[0][1]))
    # upstream forks from main after Swipe, keeps going
    fork = pos[3][1] - 14
    bend = fork - 20
    edges.append('<path class="lane" d="M%d %.1fC%d %.1f %d %.1f %d %.1fV%.1f"/>'
                 % (mx, fork, mx, bend + 4, ux, fork - 2, ux, bend, pos[2][1]))
    edges.append('<path class="lane" stroke-dasharray="3 4" d="M%d %.1fV%.1f"/>' % (ux, pos[2][1], 52))
    # hackathons: a side branch that runs the whole length
    edges.append('<path class="lane" d="M%d %.1fV%.1f"/>' % (hx, pos[7][1], pos[5][1]))
    edges.append('<path class="lane" stroke-dasharray="3 4" d="M%d %.1fV%.1f"/>' % (hx, pos[5][1], 52))
    s.raw('<g stroke-width="1.5">%s</g>' % "".join(edges))

    dots = []
    for r, x, cy in nodes:
        kind = r.get("node", "commit")
        if kind == "head":
            dots.append('<circle class="dot" cx="%d" cy="%.1f" r="6"/>' % (x, cy))
            dots.append('<circle class="ruleacc" cx="%d" cy="%.1f" r="10" stroke-width="1.5"/>' % (x, cy))
        elif kind == "future":
            dots.append('<circle class="hollow" cx="%d" cy="%.1f" r="5" stroke-width="1.5" stroke-dasharray="2 2.2"/>' % (x, cy))
        else:
            dots.append('<circle class="ink" cx="%d" cy="%.1f" r="%s"/>' % (x, cy, "5" if r["lane"] < 2 else "4"))
    s.raw("".join(dots))
    return s.render()


def main():
    os.makedirs(ASSETS, exist_ok=True)
    for name, fn in (("hero", hero), ("work", work)):
        for layout in LAYOUTS:
            for scheme in ("light", "dark"):
                path = os.path.join(ASSETS, "%s-%s-%s.svg" % (name, layout, scheme))
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(fn(layout, scheme))
                print("%-36s %6.1f KB" % (os.path.basename(path), os.path.getsize(path) / 1024))


if __name__ == "__main__":
    main()
