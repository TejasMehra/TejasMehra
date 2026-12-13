"""Shared typesetting for the profile SVGs.

Text is shaped with HarfBuzz (so kerning and ligatures are real) and drawn as
outlined glyph paths, so every SVG renders the same everywhere with no web fonts.
Each glyph is defined once in <defs> and placed with <use>.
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

# One neutral scale and one accent, per scheme. Backgrounds are GitHub's own.
PALETTES = {
    "light": {
        "bg": "#ffffff",
        "ink": "#1f2328",
        "mute": "#59636e",
        "rule": "#d1d9e0",
        "faint": "#eff2f5",
        "panel": "#f6f8fa",
        "grid": "#c9d1d9",
        "acc": "#b8401f",
    },
    "dark": {
        "bg": "#0d1117",
        "ink": "#f0f6fc",
        "mute": "#9198a1",
        "rule": "#3d444d",
        "faint": "#151b23",
        "panel": "#111720",
        "grid": "#363e4a",
        "acc": "#f0865d",
    },
}


class Face:
    def __init__(self, key, filename, axes=None, features=None, merge=False):
        font = TTFont(os.path.join(FONT_DIR, filename))
        if axes:
            # merge=True removes overlapping contours, so the glyphs can be stroked as outlines.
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
        self.features = features or {"kern": True, "liga": True}

    def shape(self, text, tracking=0.0):
        """Return [(glyph_id, x)] in font units and the total advance."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, self.features)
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
        # Newsreader at its display optical size for headings, text size for titles.
        "display": Face("d", "Newsreader[opsz,wght].ttf", {"opsz": 72, "wght": 560}, merge=True),
        "italic": Face("i", "Newsreader-Italic[opsz,wght].ttf", {"opsz": 24, "wght": 420}),
        "serif": Face("s", "Newsreader[opsz,wght].ttf", {"opsz": 16, "wght": 450}),
        "serifm": Face("t", "Newsreader[opsz,wght].ttf", {"opsz": 16, "wght": 560}),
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

    def text(self, face, s, x, y, size, cls="ink", anchor="start", tracking=0.0, attrs=""):
        glyphs, adv = face.shape(s, tracking)
        scale = size / face.upem
        width = adv * scale
        if anchor == "end":
            x -= width
        elif anchor == "middle":
            x -= width / 2
        uses = []
        for gid, gx in glyphs:
            d = face.path(gid)
            if not d:
                continue
            ref = "%s%d" % (face.key, gid)
            self.defs.setdefault(ref, d)
            uses.append('<use href="#%s" x="%d"/>' % (ref, round(gx)))
        self.body.append(
            '<g class="%s"%s transform="translate(%.2f %.2f) scale(%.5f %.5f)">%s</g>'
            % (cls, (" " + attrs) if attrs else "", x, y, scale, -scale, "".join(uses))
        )
        return width

    def raw(self, s):
        self.body.append(s)

    def render(self):
        p = self.p
        base = (
            ".ink{fill:%s}.mute{fill:%s}.acc{fill:%s}"
            ".rule{stroke:%s;fill:none}.ruleacc{stroke:%s;fill:none}"
            ".dot{fill:%s}.hollow{fill:%s;stroke:%s}.faint{fill:%s}"
            ".panel{fill:%s}.card{fill:%s;stroke:%s}.edge{fill:none;stroke:%s}"
            % (p["ink"], p["mute"], p["acc"], p["rule"], p["acc"], p["acc"], p["bg"], p["mute"], p["faint"],
               p["panel"], p["bg"], p["rule"], p["rule"])
        )
        defs = "".join(self.extra) + "".join('<path id="%s" d="%s"/>' % (k, v) for k, v in sorted(self.defs.items()))
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'role="img" aria-label="%s"><title>%s</title><style>%s%s</style><defs>%s</defs>%s</svg>\n'
            % (self.w, self.h, self.w, self.h, esc(self.label), esc(self.label), base, self.css, defs,
               "".join(self.body))
        )


def panel(s, x, y, w, h, r=16, glow=(0.88, 0.12), glow_r=0.55):
    """A rounded panel with a dot grid that fades out from one corner and a soft accent glow there."""
    p = s.p
    gx, gy = glow
    s.extra.append(
        '<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse" x="%.1f" y="%.1f">'
        '<circle cx="1.5" cy="1.5" r="1.1" fill="%s"/></pattern>'
        '<radialGradient id="fade" cx="%.2f" cy="%.2f" r="%.2f">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        '</radialGradient><mask id="fm"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#fade)"/></mask>'
        '<radialGradient id="glow" cx="%.2f" cy="%.2f" r="%.2f">'
        '<stop offset="0" stop-color="%s" stop-opacity=".20"/><stop offset="1" stop-color="%s" stop-opacity="0"/>'
        '</radialGradient><clipPath id="pc"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d"/></clipPath>'
        % (x + 6, y + 6, p["grid"], gx, gy, glow_r + 0.25, x, y, w, h, gx, gy, glow_r, p["acc"], p["acc"],
           x, y, w, h, r))
    s.raw('<rect class="panel" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d"/>' % (x, y, w, h, r))
    s.raw('<g clip-path="url(#pc)"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#dots)" mask="url(#fm)"/>'
          '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#glow)"/></g>' % (x, y, w, h, x, y, w, h))
    s.raw('<rect class="edge" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d"/>' % (x, y, w, h, r))


def header(s, f, x, y, w, left, right, size):
    """Section label in the panel's top bar: an accent square, the name, and a command on the right."""
    s.raw('<rect class="dot" x="%.1f" y="%.1f" width="7" height="7" rx="1"/>' % (x, y - size * 0.62))
    s.text(f["monom"], left, x + 15, y, size, "ink", tracking=0.14)
    if right:
        s.text(f["mono"], right, x + w, y, size, "mute", anchor="end", tracking=0.02)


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
        for bg in ("bg", "panel"):
            for k in ("ink", "mute", "acc"):
                print(scheme, bg, k, p[k], "%.2f:1" % contrast(p[k], p[bg]))
