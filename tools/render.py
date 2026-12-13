"""Shared drawing for the profile SVGs.

Text is shaped with HarfBuzz and drawn as outlined glyph paths, so every SVG renders the same everywhere
with no web fonts. Each glyph is defined once in <defs> and placed with <use>.

The look is a quiet take on late-80s / early-90s 3D games: extruded block type, hard shadows, isometric
solids and a perspective floor, in one neutral scale plus one accent.
"""

import functools
import io
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.varLib.instancer import OverlapMode

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")

PALETTES = {
    "light": {
        "bg": "#ffffff",
        "ink": "#1f2328",
        "mute": "#59636e",
        "rule": "#d1d9e0",
        "grid": "#d8dee4",
        "line": "#1f2328",  # frames and outlines
        "shade": "#1f2328",  # hard shadows
        "acc": "#c2410c",
        "accside": "#7c2d12",  # the dark side of accent solids
        "top": "#ffffff",
        "left": "#e3e8ee",
        "right": "#c4ccd5",
        "atop": "#f97316",
        "aleft": "#c2410c",
        "aright": "#7c2d12",
    },
    "dark": {
        "bg": "#0d1117",
        "ink": "#f0f6fc",
        "mute": "#9198a1",
        "rule": "#3d444d",
        "grid": "#262d37",
        "line": "#9198a1",
        "shade": "#3d444d",
        "acc": "#fb923c",
        "accside": "#9a3412",
        "top": "#3d444d",
        "left": "#262c36",
        "right": "#181d25",
        "atop": "#fb923c",
        "aleft": "#c2410c",
        "aright": "#7c2d12",
    },
}


class Face:
    def __init__(self, key, filename, axes=None, merge=False):
        font = TTFont(os.path.join(FONT_DIR, filename))
        if axes:
            mode = OverlapMode.REMOVE if merge else OverlapMode.KEEP_AND_SET_FLAGS
            font = instancer.instantiateVariableFont(font, axes, overlap=mode)
        buf = io.BytesIO()
        font.save(buf)
        data = buf.getvalue()
        self.key = key
        self.tt = TTFont(io.BytesIO(data))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data))

    def shape(self, text, tracking=0.0):
        """Return [(glyph_id, x)] in font units and the total advance."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        out, x = [], 0
        track = tracking * self.upem
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance + track
        if out:
            x -= track
        return out, x

    @functools.lru_cache(maxsize=None)
    def path(self, gid):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: "%d" % round(v))
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()

    def width(self, text, size, tracking=0.0):
        return self.shape(text, tracking)[1] * size / self.upem


@functools.lru_cache(maxsize=None)
def faces():
    return {
        # Archivo at its widest and heaviest: the extruded title face.
        "block": Face("b", "Archivo[wdth,wght].ttf", {"wdth": 125, "wght": 900}, merge=True),
        "head": Face("h", "Archivo[wdth,wght].ttf", {"wdth": 112, "wght": 750}),
        "sans": Face("s", "Archivo[wdth,wght].ttf", {"wdth": 100, "wght": 420}),
        "sansm": Face("t", "Archivo[wdth,wght].ttf", {"wdth": 100, "wght": 600}),
        "pixel": Face("p", "Silkscreen-Regular.ttf"),
        "mono": Face("m", "IBMPlexMono-Regular.ttf"),
        "monom": Face("n", "IBMPlexMono-Medium.ttf"),
    }


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def wrap(face, text, size, max_width, tracking=0.0):
    lines, line = [], ""
    for word in text.split():
        trial = word if not line else line + " " + word
        if line and face.width(trial, size, tracking) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


class Svg:
    def __init__(self, width, height, scheme, label, css=""):
        self.w, self.h = width, height
        self.p = PALETTES[scheme]
        self.label = label
        self.css = css
        self.defs = {}
        self.extra = []
        self.body = []

    def glyphs(self, face, s, x, y, size, anchor="start", tracking=0.0):
        """The positioned glyphs of a line, as an unstyled <g>, and its width."""
        gl, adv = face.shape(s, tracking)
        scale = size / face.upem
        width = adv * scale
        if anchor == "end":
            x -= width
        elif anchor == "middle":
            x -= width / 2
        uses = []
        for gid, gx in gl:
            d = face.path(gid)
            if not d:
                continue
            ref = "%s%d" % (face.key, gid)
            self.defs.setdefault(ref, d)
            uses.append('<use href="#%s" x="%d"/>' % (ref, round(gx)))
        return ('<g transform="translate(%.2f %.2f) scale(%.5f %.5f)">%s</g>'
                % (x, y, scale, -scale, "".join(uses))), width

    def text(self, face, s, x, y, size, cls="ink", anchor="start", tracking=0.0):
        g, width = self.glyphs(face, s, x, y, size, anchor, tracking)
        self.body.append('<g class="%s">%s</g>' % (cls, g))
        return width

    def extrude(self, gid, markup, depth, front="ink", side="side", fcls=""):
        """Draw markup as a solid: `depth` 1 px copies down and to the right, then the face on top."""
        self.extra.append('<g id="%s">%s</g>' % (gid, markup))
        layers = "".join('<use href="#%s" x="%.1f" y="%.1f"/>' % (gid, i / 2, i / 2) for i in range(2 * depth, 0, -1))
        self.body.append('<g class="%s">%s</g>' % (side, layers))
        self.body.append('<use class="%s %s" href="#%s"/>' % (front, fcls, gid))

    def raw(self, s):
        self.body.append(s)

    def render(self):
        p = self.p
        base = (
            ".ink{fill:%s}.mute{fill:%s}.acc{fill:%s}.bgf{fill:%s}.side{fill:%s}.accside{fill:%s}"
            ".rule{stroke:%s;fill:none}.grid{stroke:%s;fill:none}.line{stroke:%s;fill:none}"
            ".shade{fill:%s}.top{fill:%s}.left{fill:%s}.right{fill:%s}"
            ".atop{fill:%s}.aleft{fill:%s}.aright{fill:%s}.accl{stroke:%s;fill:none}"
            % (p["ink"], p["mute"], p["acc"], p["bg"], p["shade"], p["accside"],
               p["rule"], p["grid"], p["line"], p["shade"], p["top"], p["left"], p["right"],
               p["atop"], p["aleft"], p["aright"], p["acc"])
        )
        defs = "".join(self.extra) + "".join('<path id="%s" d="%s"/>' % (k, v) for k, v in sorted(self.defs.items()))
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'role="img" aria-label="%s"><title>%s</title><style>%s%s</style><defs>%s</defs>%s</svg>\n'
            % (self.w, self.h, self.w, self.h, esc(self.label), esc(self.label), base, self.css, defs,
               "".join(self.body))
        )


# ---------------------------------------------------------------- shapes


def block(s, x, y, w, h, depth=6, face="bgf", shadow="shade", stroke=1.5):
    """A flat panel with a hard shadow: a solid offset by `depth`, like a slab seen at 45 degrees."""
    d = depth
    s.raw('<path class="%s" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fz"/>'
          % (shadow, x + w, y, x + w + d, y + d, x + w + d, y + h + d, x + d, y + h + d, x, y + h, x + w, y + h))
    s.raw('<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>' % (face, x, y, w, h))
    s.raw('<rect class="line" x="%.1f" y="%.1f" width="%.1f" height="%.1f" stroke-width="%.1f"/>'
          % (x, y, w, h, stroke))


def cuboid(s, bx, by, a, h, faces=("top", "left", "right")):
    """An isometric (2:1) box standing on the ground at (bx, by), half-width a, height h."""
    t, l, r = faces
    top = (bx, by - h - a / 2, bx + a, by - h, bx, by - h + a / 2, bx - a, by - h)
    left = (bx - a, by - h, bx, by - h + a / 2, bx, by + a / 2, bx - a, by)
    right = (bx, by - h + a / 2, bx + a, by - h, bx + a, by, bx, by + a / 2)
    for cls, pts in ((l, left), (r, right), (t, top)):
        s.raw('<path class="%s" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fz"/>' % ((cls,) + pts))
    s.raw('<path class="line" stroke-width="1.25" stroke-linejoin="round" '
          'd="M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZM%.1f %.1fV%.1fL%.1f %.1fL%.1f %.1fV%.1fM%.1f %.1fV%.1f"/>'
          % (bx, by - h - a / 2, bx + a, by - h, bx, by - h + a / 2, bx - a, by - h,
             bx - a, by - h, by, bx, by + a / 2, bx + a, by, by - h, bx, by - h + a / 2, by + a / 2))


def tab(s, f, x, y, label, size=16, right=None, width=None):
    """Section header: the label, in a pixel face, reversed out of a solid tab; then a rule to the right edge."""
    tw = f["pixel"].width(label, size, 0.06)
    h = size + 14
    s.raw('<rect class="ink" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>' % (x, y, tw + 20, h))
    s.text(f["pixel"], label, x + 10, y + h / 2 + size * 0.36, size, "bgf", tracking=0.06)
    if width:
        s.raw('<line class="line" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke-width="2"/>'
              % (x, y + h - 1, x + width, y + h - 1))
        if right:
            s.text(f["mono"], right, x + width, y + h - 10, 11.5, "mute", anchor="end", tracking=0.08)
    return y + h


def contrast(a, b):
    def lum(h):
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


if __name__ == "__main__":
    for scheme, p in PALETTES.items():
        for k in ("ink", "mute", "acc"):
            print(scheme, k, p[k], "%.2f:1" % contrast(p[k], p["bg"]))
