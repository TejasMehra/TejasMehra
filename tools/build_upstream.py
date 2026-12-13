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

from render import Svg, faces, wrap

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
    n_merged = sum(r["state"] == "MERGED" for r in rows)
    summary = "%d pull request%s · %d merged" % (len(rows), "" if len(rows) == 1 else "s", n_merged)
    label = "Upstream: pull requests to open-source projects, regenerated daily. %s. %s" % (
        summary[0].upper() + summary[1:],
        " ".join("%s #%d, %s: %s." % (r["repo"], r["number"], r["state"].lower(), r["title"]) for r in rows))
    mono, title_size, lead = (12.5, 17.5, 23) if wide else (11.5, 16, 20)

    s = Svg(W, 10, scheme, label)
    s.css = ".sep{stroke:%s}" % s.p["rule"]
    s.text(f["monom"], "UPSTREAM", 0, 20, mono if wide else 11.5, "ink", tracking=0.12)
    s.text(f["mono"], summary, W, 20, mono if wide else 11.5, "mute", anchor="end", tracking=0.02)
    s.raw('<line class="rule" x1="0" y1="34.5" x2="%d" y2="34.5"/>' % W)

    y = 34
    repo_x = 26
    # Repo line on top, title below: holds up for any length of repository name.
    title_x = repo_x
    title_w = W - repo_x
    for i, r in enumerate(rows):
        y += 32
        first = y
        merged = r["state"] == "MERGED"
        s.text(f["mono"], r["repo"], repo_x, y, mono, "ink")
        s.text(f["mono"], "#%d" % r["number"], repo_x + f["mono"].width(r["repo"] + " ", mono), y, mono, "mute")
        s.text(f["monom"] if merged else f["mono"], "MERGED" if merged else "OPEN", W, y, mono - 1,
               "acc" if merged else "mute", anchor="end", tracking=0.1)
        cy = y - mono * 0.36
        if merged:
            s.raw('<circle class="dot" cx="7" cy="%.1f" r="5"/>' % cy)
        else:
            s.raw('<circle class="hollow" cx="7" cy="%.1f" r="4.5" stroke-width="1.5"/>' % cy)
        ty = y + lead + (3 if wide else 1)
        for line in wrap(f["serif"], r["title"], title_size, title_w):
            s.text(f["serif"], line, title_x, ty, title_size, "ink")
            ty += lead
        y = max(y, ty - lead)
        if i < len(rows) - 1:
            s.raw('<line class="sep" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (repo_x, y + 15.5, W, y + 15.5))
    y += 44
    s.raw('<line class="rule" x1="0" y1="%.1f" x2="%d" y2="%.1f"/>' % (y - 18.5, W, y - 18.5))
    s.text(f["mono"], "Regenerated daily from the GitHub API.", 0, y, mono - 1, "mute")
    s.h = int(y + 6)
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
