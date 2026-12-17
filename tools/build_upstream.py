"""Build the Upstream ledger: assets/upstream-{wide,narrow}-{light,dark}.svg

Lists my pull requests to public repositories owned by organizations (not mine, not my employers'),
merged or open, straight from the GitHub API. The output only depends on that data, so the scheduled
workflow commits only when a pull request changes.

    GITHUB_TOKEN=... python tools/build_upstream.py
"""

import json
import os
import re
import sys
import urllib.request

from render import Svg, block, faces, tab, wrap

HERE = os.path.dirname(__file__)
ASSETS = os.path.join(HERE, "..", "assets")
CONFIG = json.load(open(os.path.join(HERE, "upstream.json"), encoding="utf-8"))
LAYOUTS = {"wide": 840, "narrow": 400}
GAP = 18

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    pullRequests(first: 100, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title state createdAt mergedAt
        repository { nameWithOwner isPrivate owner { __typename login } }
      }
    }
  }
}
"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    prs, cursor = [], None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": CONFIG["login"], "cursor": cursor}}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
            "Authorization": "bearer " + token, "Content-Type": "application/json", "User-Agent": "profile-ledger"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        if data.get("errors"):
            sys.exit("GitHub API error: %s" % data["errors"])
        page = data["data"]["user"]["pullRequests"]
        prs.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            return prs
        cursor = page["pageInfo"]["endCursor"]


def select(prs):
    exclude = {o.lower() for o in CONFIG.get("exclude_owners", [])} | {CONFIG["login"].lower()}
    rows = []
    for pr in prs:
        repo = pr["repository"]
        owner = repo["owner"]
        if repo["isPrivate"] or owner["__typename"] != "Organization" or owner["login"].lower() in exclude:
            continue
        if pr["state"] not in ("OPEN", "MERGED"):
            continue
        rows.append(dict(repo=repo["nameWithOwner"], number=pr["number"], title=re.sub(r"\s*[\u2013\u2014]\s*", ", ", pr["title"].strip()),
                         state=pr["state"], when=pr["mergedAt"] or pr["createdAt"]))
    # merged first, newest first within each group
    merged = sorted([r for r in rows if r["state"] == "MERGED"], key=lambda r: r["when"], reverse=True)
    open_ = sorted([r for r in rows if r["state"] == "OPEN"], key=lambda r: r["when"], reverse=True)
    return merged + open_


def clip(face, text, size, width):
    """Cut text to fit the width, ending in an ellipsis."""
    if face.width(text, size) <= width:
        return text
    while text and face.width(text + "…", size) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def ledger(rows, layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    merged = [r for r in rows if r["state"] == "MERGED"]
    pending = [r for r in rows if r["state"] == "OPEN"]
    orgs = sorted({r["repo"].split("/")[0] for r in pending}, key=str.lower)
    label = ("Open source: %d pull requests to public projects, %d merged and %d in review. %s "
             "In review at %s. Regenerated daily from the GitHub API." % (
                 len(rows), len(merged), len(pending),
                 " ".join("Merged: %s #%d, %s." % (r["repo"], r["number"], r["title"]) for r in merged),
                 ", ".join(orgs) or "none"))

    s = Svg(W, 10, scheme, label)
    right_w = W - 6
    y = tab(s, f, 0, 0, "OPEN SOURCE", 16, "PULL REQUESTS", right_w) + 22
    card_y = y
    s.body, body = [], s.body
    pad = 20 if wide else 16
    y += pad + 14

    # progress: one segment per pull request, filled once it is merged
    seg_w, seg_gap, seg_h = (16, 4, 12) if wide else (12, 3, 10)
    x = pad
    for r in merged + pending:
        cls = "acc" if r["state"] == "MERGED" else "bgf"
        s.raw('<rect class="%s" x="%.1f" y="%.1f" width="%d" height="%d"/>' % (cls, x + .75, y - seg_h + .75, seg_w - 1.5, seg_h - 1.5))
        s.raw('<rect class="line" x="%.1f" y="%.1f" width="%d" height="%d" stroke-width="1.5"/>' % (x + .75, y - seg_h + .75, seg_w - 1.5, seg_h - 1.5))
        x += seg_w + seg_gap
    status = "%d MERGED  ·  %d IN REVIEW" % (len(merged), len(pending))
    if wide:
        s.text(f["mono"], status, x + 10, y - 1, 11.5, "mute", tracking=0.08)
    else:
        y += 24
        s.text(f["mono"], status, pad, y, 11, "mute", tracking=0.08)

    for r in merged[:3]:
        y += 34
        title = re.sub(r"^\[[A-Z]+-\d+\]\s*", "", r["title"])
        ref = "%s #%d" % (r["repo"], r["number"])
        mw = s.text(f["monom"], "MERGED", pad, y, 11, "acc", tracking=0.1)
        if wide:
            w = s.text(f["mono"], ref, pad + mw + 14, y, 12.5, "mute")
            x0 = pad + mw + 14 + w + 14
            s.text(f["sans"], clip(f["sans"], title, 15, right_w - pad - x0), x0, y, 15, "ink")
        else:
            s.text(f["mono"], ref, pad + mw + 12, y, 12, "mute")
            y += 22
            s.text(f["sans"], clip(f["sans"], title, 15, right_w - 2 * pad), pad, y, 15, "ink")
    if len(merged) > 3:
        y += 26
        s.text(f["mono"], "and %d more" % (len(merged) - 3), pad, y, 12.5, "mute")
    if orgs:
        y += 30
        w = s.text(f["sans"], "In review at ", pad, y, 15, "mute")
        rest = ", ".join(orgs) + "."
        if pad + w + f["sansm"].width(rest, 15) <= right_w - pad:
            s.text(f["sansm"], rest, pad + w, y, 15, "ink")
        else:
            for line in wrap(f["sansm"], rest, 15, right_w - 2 * pad):
                y += 22
                s.text(f["sansm"], line, pad, y, 15, "ink")
    y += pad
    inner, s.body = s.body, body
    block(s, 0, card_y, right_w, y - card_y, depth=5)
    s.body.extend(inner)
    s.h = int(y + 6 + GAP)
    return s.render()


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--from-json":
        prs = json.load(open(sys.argv[2], encoding="utf-8"))
    else:
        prs = fetch()
    rows = select(prs)
    os.makedirs(ASSETS, exist_ok=True)
    for layout in LAYOUTS:
        for scheme in ("light", "dark"):
            path = os.path.join(ASSETS, "upstream-%s-%s.svg" % (layout, scheme))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(ledger(rows, layout, scheme))
            print("%-32s %6.1f KB  %d rows" % (os.path.basename(path), os.path.getsize(path) / 1024, len(rows)))


if __name__ == "__main__":
    main()
