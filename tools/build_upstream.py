"""Build the Upstream ledger: assets/upstream-{wide,narrow}-{light,dark}.svg

Lists my pull requests to public repositories owned by organizations (not mine, not my employers'),
merged or open, straight from the GitHub API. The output only depends on that data, so the scheduled
workflow commits only when a pull request changes.

    GITHUB_TOKEN=... python tools/build_upstream.py
"""

import json
import os
import sys
import urllib.request

from render import Svg, faces, header, panel, wrap

HERE = os.path.dirname(__file__)
ASSETS = os.path.join(HERE, "..", "assets")
CONFIG = json.load(open(os.path.join(HERE, "upstream.json"), encoding="utf-8"))
LAYOUTS = {"wide": 840, "narrow": 400}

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
        rows.append(dict(repo=repo["nameWithOwner"], number=pr["number"], title=pr["title"].strip(),
                         state=pr["state"], when=pr["mergedAt"] or pr["createdAt"]))
    # merged first, newest first within each group
    merged = sorted([r for r in rows if r["state"] == "MERGED"], key=lambda r: r["when"], reverse=True)
    open_ = sorted([r for r in rows if r["state"] == "OPEN"], key=lambda r: r["when"], reverse=True)
    return merged + open_


def ledger(rows, layout, scheme):
    f = faces()
    W = LAYOUTS[layout]
    wide = layout == "wide"
    pad = 36 if wide else 20
    n_merged = sum(r["state"] == "MERGED" for r in rows)
    summary = "%d PRs · %d merged" % (len(rows), n_merged)
    label = "Upstream: pull requests to open-source projects, regenerated daily. %d pull requests, %d merged. %s" % (
        len(rows), n_merged,
        " ".join("%s #%d, %s: %s." % (r["repo"], r["number"], r["state"].lower(), r["title"]) for r in rows))
    mono, title_size, lead = (12.5, 17.5, 23) if wide else (11.5, 16, 20)
    hsize = 12.5 if wide else 11
    top = pad + 14

    s = Svg(W, 10, scheme, label)
    s.css = ".sep{stroke:%s}.state{fill:none;stroke:%s}.statem{fill:none;stroke:%s}" % (
        s.p["rule"], s.p["rule"], s.p["acc"])
    body, saved = [], s.body
    s.body = body

    y = top + 16
    repo_x = pad + 22
    title_w = W - pad - repo_x
    for i, r in enumerate(rows):
        y += 32
        merged = r["state"] == "MERGED"
        s.text(f["mono"], r["repo"], repo_x, y, mono, "ink")
        s.text(f["mono"], "#%d" % r["number"], repo_x + f["mono"].width(r["repo"] + " ", mono), y, mono, "mute")
        word = "MERGED" if merged else "OPEN"
        face = f["monom"] if merged else f["mono"]
        ww = face.width(word, mono - 1.5, 0.1)
        if wide:  # on a phone the dot alone carries the state; the footer has the key
            s.raw('<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="19" rx="9.5"/>'
                  % ("statem" if merged else "state", W - pad - ww - 16 + .5, y - 13.5, ww + 16))
            s.text(face, word, W - pad - 8, y, mono - 1.5, "acc" if merged else "mute", anchor="end", tracking=0.1)
        cy = y - mono * 0.36
        if merged:
            s.raw('<circle class="dot" cx="%d" cy="%.1f" r="5"/>' % (pad + 6, cy))
        else:
            s.raw('<circle class="hollow" cx="%d" cy="%.1f" r="4.5" stroke-width="1.5"/>' % (pad + 6, cy))
        ty = y + lead + (3 if wide else 1)
        for line in wrap(f["serif"], r["title"], title_size, title_w):
            s.text(f["serif"], line, repo_x, ty, title_size, "ink")
            ty += lead
        y = max(y, ty - lead)
        if i < len(rows) - 1:
            s.raw('<line class="sep" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (repo_x, y + 15.5, W - pad, y + 15.5))
    y += 46
    s.raw('<line class="edge" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (pad, y - 20.5, W - pad, y - 20.5))
    fm = mono - 1
    s.raw('<circle class="dot" cx="%d" cy="%.1f" r="4"/>' % (pad + 4, y - fm * 0.36))
    x = pad + 13 + s.text(f["mono"], "merged", pad + 13, y, fm, "mute")
    s.raw('<circle class="hollow" cx="%.1f" cy="%.1f" r="3.6" stroke-width="1.4"/>' % (x + 18, y - fm * 0.36))
    s.text(f["mono"], "open", x + 27, y, fm, "mute")
    s.text(f["mono"], "Regenerated daily from the GitHub API." if wide else "Updated daily.", W - pad, y, fm, "mute", anchor="end")
    H = int(y + pad - 10)
    s.h = H
    s.body = saved
    panel(s, 0.5, 0.5, W - 1, H - 1, glow=(0.0, 0.0), glow_r=0.4)
    header(s, f, pad, top, W - 2 * pad, "UPSTREAM", summary, hsize)
    s.raw('<line class="edge" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (pad, top + 16.5, W - pad, top + 16.5))
    s.body.extend(body)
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
