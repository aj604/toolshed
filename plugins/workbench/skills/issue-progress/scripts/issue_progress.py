#!/usr/bin/env python3
"""Progress report for a GitHub issue graph (sub-issues + blocked-by edges).

Usage: issue_progress.py ROOT [--repo OWNER/NAME] [--out DIR] [--note N=TEXT ...]

ROOT is an issue number in --repo (default: the current gh repo) or OWNER/NAME#N.
Writes DIR/issue-<ROOT>.json and .html and prints a text summary.

Counts leaf issues (no sub-issues of their own). Each leaf is one of:
  done     closed as completed
  dropped  closed as not planned or duplicate; not counted as done or left
  flight   open, and an open PR says "Closes #N" or a --note names it
  blocked  open, and it or an ancestor has an open blocker
  ready    open otherwise
"""
import argparse, datetime, html, json, os, re, subprocess, sys
from pathlib import Path

STATES = ("done", "flight", "ready", "blocked")
LABEL = {"done": "Done", "flight": "In flight", "ready": "Ready", "blocked": "Blocked", "dropped": "Dropped"}
CLOSE_KW = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b:?[ \t]+((?:(?:[\w.-]+/[\w.-]+)?#\d+(?:[ \t]*,[ \t]*|[ \t]+and[ \t]+|[ \t]+)?)+)", re.I)
PAGE = int(os.environ.get("ISSUE_PROGRESS_PAGE", "100"))  # lowered only to exercise paging
REF = re.compile(r"(?:([\w.-]+/[\w.-]+))?#(\d+)")


class GhError(SystemExit):
    pass


# ---------------------------------------------------------------- fetching

def gh_graphql(query, partial=False, **variables):
    """Run one query. With partial=True, return the data GitHub did resolve despite errors."""
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        args += ["-F", f"{k}={v}"]
    try:
        p = subprocess.run(args, capture_output=True, text=True)
    except FileNotFoundError:
        raise GhError("gh CLI not found; install it and run `gh auth login`.")
    if p.returncode != 0:
        try:
            body = json.loads(p.stdout)
            if partial and body.get("data"):
                return body["data"]
            errs = body.get("errors") or []
            msg = "; ".join(e.get("message", str(e)) for e in errs)
        except (json.JSONDecodeError, AttributeError):
            msg = ""
        raise GhError(f"gh api graphql failed: {msg or p.stderr.strip() or 'exit ' + str(p.returncode)}")
    return json.loads(p.stdout)["data"]


ISSUE_FIELDS = f"""id number title state stateReason repository{{nameWithOwner}}
 subIssues(first:{PAGE}){{pageInfo{{hasNextPage endCursor}} nodes{{id}}}}
 blockedBy(first:{PAGE}){{pageInfo{{hasNextPage endCursor}} nodes{{number state repository{{nameWithOwner}}}}}}"""


def ref_of(node):
    return f"{node['repository']['nameWithOwner']}#{node['number']}"


def _page_rest(issue_id, conn, cursor):
    """Fetch the remaining pages of one connection on one issue."""
    sel = "nodes{id}" if conn == "subIssues" else "nodes{number state repository{nameWithOwner}}"
    nodes = []
    while cursor:
        q = (f'query($id:ID!,$c:String){{node(id:$id){{... on Issue{{{conn}(first:{PAGE},after:$c)'
             f'{{pageInfo{{hasNextPage endCursor}} {sel}}}}}}}}}')
        c = gh_graphql(q, id=issue_id, c=cursor)["node"][conn]
        nodes += c["nodes"]
        cursor = c["pageInfo"]["endCursor"] if c["pageInfo"]["hasNextPage"] else None
    return nodes


def _record(r):
    subs = r["subIssues"]["nodes"] + (
        _page_rest(r["id"], "subIssues", r["subIssues"]["pageInfo"]["endCursor"])
        if r["subIssues"]["pageInfo"]["hasNextPage"] else [])
    blocks = r["blockedBy"]["nodes"] + (
        _page_rest(r["id"], "blockedBy", r["blockedBy"]["pageInfo"]["endCursor"])
        if r["blockedBy"]["pageInfo"]["hasNextPage"] else [])
    return {"title": r["title"], "state": r["state"].lower(),
            "reason": (r["stateReason"] or "").lower(),
            "kid_ids": [s["id"] for s in subs],
            "blockedBy": sorted(ref_of(b) for b in blocks if b and b["state"] == "OPEN")}


def fetch_tree(owner, name, number):
    """Breadth-first by node id, so sub-issues in other repos resolve correctly."""
    q = f'query($o:String!,$n:String!,$i:Int!){{repository(owner:$o,name:$n){{issue(number:$i){{{ISSUE_FIELDS}}}}}}}'
    root = gh_graphql(q, o=owner, n=name, i=number)["repository"]["issue"]
    if root is None:
        raise GhError(f"{owner}/{name}#{number} not found (or not an issue).")
    graph, id_to_ref, skipped = {}, {}, []
    pending = [root]
    while pending:
        for r in pending:
            ref = ref_of(r)
            id_to_ref[r["id"]] = ref
            graph[ref] = _record(r)
        want = [i for v in graph.values() for i in v["kid_ids"] if i not in id_to_ref]
        want = list(dict.fromkeys(want))
        pending = []
        for i in range(0, len(want), 50):
            ids = json.dumps(want[i:i + 50])
            nodes = gh_graphql(f"query{{nodes(ids:{ids}){{... on Issue{{{ISSUE_FIELDS}}}}}}}", partial=True)["nodes"]
            pending += [n for n in nodes if n and n.get("id")]
            for missing in want[i:i + 50]:
                if not any(n and n.get("id") == missing for n in nodes):
                    id_to_ref[missing] = None  # no access or deleted
                    skipped.append(missing)
    for v in graph.values():
        v["kids"] = [id_to_ref[i] for i in v.pop("kid_ids") if id_to_ref.get(i)]
    if skipped:
        print(f"note: skipped {len(skipped)} sub-issue(s) this token cannot read", file=sys.stderr)
    return ref_of(root), graph


def open_pr_closers(owner, name):
    """(issue ref -> [{number, draft, base}], default branch) for open PRs that close an issue."""
    q = '''query($o:String!,$n:String!,$c:String){repository(owner:$o,name:$n){
      defaultBranchRef{name}
      pullRequests(states:OPEN,first:%d,after:$c){pageInfo{hasNextPage endCursor}
      nodes{number isDraft baseRefName body closingIssuesReferences(first:50){nodes{number repository{nameWithOwner}}}}}}}''' % PAGE
    out, cursor = {}, None
    while True:
        repo = gh_graphql(q, o=owner, n=name, **({"c": cursor} if cursor else {}))["repository"]
        prs = repo["pullRequests"]
        for p in prs["nodes"]:
            pr = {"number": p["number"], "draft": p["isDraft"], "base": p["baseRefName"]}
            for ref in closed_refs(p["body"] or "", f"{owner}/{name}") | {
                    ref_of(r) for r in p["closingIssuesReferences"]["nodes"]}:
                out.setdefault(ref, []).append(pr)
        if not prs["pageInfo"]["hasNextPage"]:
            return out, (repo["defaultBranchRef"] or {}).get("name")
        cursor = prs["pageInfo"]["endCursor"]


def closed_refs(body, repo):
    """Every issue a PR body closes: 'Closes #1, #2 and owner/x#3'."""
    refs = set()
    for m in CLOSE_KW.finditer(body):
        for r, n in REF.findall(m.group(1)):
            refs.add(f"{r or repo}#{n}")
    return refs


# ---------------------------------------------------------------- analysis (pure)

def analyse(g, root, closers, notes, default_branch=None):
    """g: ref -> {title, state, reason, kids[refs], blockedBy[open refs]}.
    closers: ref -> [{number, draft, base}] for open PRs that close it."""
    warnings = []
    parent = {k: n for n, v in g.items() for k in v["kids"]}

    def leaves(n):
        return [n] if not g[n]["kids"] else [l for k in g[n]["kids"] for l in leaves(k)]

    def ancestry(n):
        while n in g:
            yield n
            n = parent.get(n)

    def blockers(n):
        return sorted({b for a in ancestry(n) for b in g[a]["blockedBy"]} - set(ancestry(n)))

    status = {}
    for n in dict.fromkeys(leaves(root)):
        v = g[n]
        if v["state"] == "closed":
            status[n] = "done" if v["reason"] in ("completed", "") else "dropped"
        elif n in notes or n in closers:
            status[n] = "flight"
        else:
            status[n] = "blocked" if blockers(n) else "ready"
    live = lambda n: status.get(n) in ("flight", "ready", "blocked")
    open_leaves = sorted(n for n in status if live(n))

    for n in sorted(set(notes) - set(status)):
        warnings.append(f"--note {n}: " + ("not a leaf; note its open sub-issues instead" if n in g else "not in this graph"))
    for n in sorted(set(notes) & set(status)):
        if not live(n):
            warnings.append(f"--note {n}: issue is already closed")

    # Open leaves waiting on open leaves (a parent blocker means all its open leaves).
    waits, external = {}, set()
    for x in open_leaves:
        deps = set()
        for b in blockers(x):
            if b in g:
                deps |= {l for l in leaves(b) if live(l) and l != x}
            else:
                external.add(b)
        waits[x] = deps
    dependents = {x: set() for x in open_leaves}
    for x, deps in waits.items():
        for d in deps:
            dependents[d].add(x)

    def unlocks(n):
        seen, stack = set(), [n]
        while stack:
            for d in dependents[stack.pop()]:
                if d not in seen and d != n:
                    seen.add(d)
                    stack.append(d)
        return seen

    # Longest serial chain. Back edges (cycles) are skipped and reported.
    memo, active, path = {}, {}, []

    def cycle_details(loop):
        # Recover the recorded links only for edges in the reported loop.
        for x, y in zip(loop, loop[1:]):
            sources = list(ancestry(x))
            targets = set(ancestry(y)) - set(sources)
            for a in sources:
                for b in sorted(targets.intersection(g[a]["blockedBy"])):
                    if a != x or b != y:
                        source = x if a == x else f"{x}'s ancestor {a}"
                        target = y if b == y else f"{y}'s ancestor {b}"
                        yield f" {source} is blocked by {target}."

    def chain(n):
        if n in memo:
            return memo[n]
        active[n] = len(path)
        path.append(n)
        best = []
        for d in sorted(waits[n]):
            if d in active:
                loop = path[active[d]:] + [d]
                warnings.append(f"blocked-by cycle (each waits for the next): {' → '.join(loop)}. "
                                f"Critical path skips {n} waiting on {d}." + "".join(cycle_details(loop)))
                continue
            c = chain(d)
            if len(c) > len(best):
                best = c
        path.pop()
        del active[n]
        memo[n] = best + [n]
        return memo[n]

    sys.setrecursionlimit(max(1000, 4 * len(open_leaves) + 100))
    critical = []
    for n in open_leaves:
        c = chain(n)
        if len(c) > len(critical):
            critical = c

    # What leaf counts hide.
    landing = sorted(n for n, v in g.items() if v["kids"] and v["state"] == "open"
                     and not any(live(l) for l in leaves(n)))
    stragglers = sorted(n for n, v in g.items() if v["kids"] and v["state"] == "closed"
                        and any(live(l) for l in leaves(n)))
    for n in stragglers:
        warnings.append(f"{n} is closed but has open sub-issues")

    # Things that will not close themselves.
    manual_close = []
    for b in sorted({b for x in open_leaves for b in blockers(x) if b in g and g[b]["kids"]}):
        gated = sorted(x for x in open_leaves if b in blockers(x))
        below = sorted(l for l in leaves(b) if live(l))
        manual_close.append({"issue": b, "gates": gated, "open_below": below,
                             # due: nothing left below it, or everything left is already in flight
                             "due": all(status[l] == "flight" for l in below)})
    # Count a PR once even when it closes several leaves or their parent.
    by_pr = {}
    for n in sorted(closers.keys() & g.keys()):
        if g[n]["state"] == "open":
            for pr in closers[n]:
                _, issues = by_pr.setdefault(pr["number"], (pr, []))
                issues.append(n)

    by_base, drafts = {}, []
    for number, (pr, issues) in by_pr.items():
        label = f"#{number} ({', '.join(issues)})"
        if default_branch and pr["base"] != default_branch:
            by_base.setdefault(pr["base"], []).append(label)
        if pr["draft"]:
            drafts.append(label)
    pr_hazards = [f"{'PR targets' if len(v) == 1 else str(len(v)) + ' PRs target'} {base}, not {default_branch}; "
                  f"GitHub auto-closes issues only from merges into the default branch: {', '.join(v)}"
                  for base, v in sorted(by_base.items())]
    if drafts:
        pr_hazards.append(f"{'PR' if len(drafts) == 1 else str(len(drafts)) + ' PRs'} still draft: {', '.join(drafts)}")
    for n in sorted(n for n in closers if n in g and g[n]["kids"] and g[n]["state"] == "open"):
        numbers = ", ".join(f"#{p['number']}" for p in closers[n])
        pr_hazards.append(f"Parent {n} is linked to landing work in {numbers}")

    def row(f):
        L = list(dict.fromkeys(leaves(f)))
        return {"issue": f, "title": g[f]["title"], "state": g[f]["state"],
                "counts": {s: [n for n in L if status[n] == s] for s in STATES + ("dropped",)}}

    # One group per sub-issue that has children; the root's leaf sub-issues share one group.
    tops = g[root]["kids"] or [root]
    groups = [{"issue": t, "title": g[t]["title"], "rows": [row(f) for f in g[t]["kids"]]}
              for t in tops if g[t]["kids"]]
    direct = [t for t in tops if not g[t]["kids"]]
    if direct:
        groups.append({"issue": root, "title": "Direct sub-issues", "rows": [row(t) for t in direct]})

    items = [{"issue": n, "title": g[n]["title"], "status": status[n],
              "prs": [p["number"] for p in closers.get(n, [])], "note": notes.get(n, ""),
              "blockers": blockers(n), "unlocks": len(unlocks(n))} for n in open_leaves]
    items.sort(key=lambda i: (STATES.index(i["status"]), -i["unlocks"], i["issue"]))
    totals = {s: sum(1 for n in status if status[n] == s) for s in STATES + ("dropped",)}
    return {"root": root, "title": g[root]["title"], "root_state": g[root]["state"],
            "totals": totals, "leaves": totals["done"] + len(open_leaves),
            "groups": groups, "open": items, "critical_path": critical,
            "external_blockers": sorted(external), "landing": landing,
            "dropped": sorted(n for n in status if status[n] == "dropped"),
            "manual_close": manual_close, "pr_hazards": pr_hazards,
            "warnings": warnings}


# ---------------------------------------------------------------- output

def short(title, n=60):
    t = title.split(": ", 1)[-1] if title.lower().startswith(("feature", "epic", "hardening")) else title
    return t if len(t) <= n else t[: n - 1] + "…"


def make_label(repo):
    """Label refs in this repo as #N; .text() does the same inside free text."""
    def lab(ref):
        return ref[len(repo):] if ref.startswith(repo + "#") else ref
    lab.text = lambda s: s.replace(repo + "#", "#")
    return lab


def render_html(r, g, lab, generated):
    def bar(counts):
        total = sum(len(counts[s]) for s in STATES)
        segs = ""
        for s in STATES:
            ns = counts[s]
            if not ns:
                continue
            tip = f"{LABEL[s]}: {len(ns)} of {total}"
            if s != "done":
                tip += "\n" + "\n".join(f"{lab(n)} {short(g[n]['title'])}" for n in ns[:10]) + ("\n…" if len(ns) > 10 else "")
            segs += f'<span class="seg {s}" style="flex:{len(ns)}" data-tip="{html.escape(tip)}"></span>'
        return segs, total

    body = ""
    for grp in r["groups"]:
        tag = "" if grp["title"] == "Direct sub-issues" else f" {lab(grp['issue'])}"
        body += f'<h3>{html.escape(short(grp["title"], 70))}{tag}</h3>'
        for row in grp["rows"]:
            segs, total = bar(row["counts"])
            if not total:
                continue
            body += (f'<div class="row"><div class="name">{html.escape(short(row["title"], 48))} {lab(row["issue"])}</div>'
                     f'<div class="bar">{segs}</div><div class="num">{len(row["counts"]["done"])}/{total}</div></div>')

    def table(s, open_=False):
        its = [i for i in r["open"] if i["status"] == s]
        if not its:
            return ""
        rows = ""
        for i in its:
            bits = []
            if i["note"]:
                bits.append(i["note"])
            if i["prs"]:
                bits.append("PR " + ", ".join(f"#{p}" for p in i["prs"]))
            if s == "blocked":
                bits.append("blocked by " + ", ".join(lab(b) for b in i["blockers"]))
            if i["unlocks"]:
                bits.append(f"unlocks {i['unlocks']}")
            rows += (f'<tr><td>{lab(i["issue"])}</td><td>{html.escape(short(i["title"], 95))}</td>'
                     f'<td>{html.escape(" · ".join(bits))}</td></tr>')
        return (f'<details{" open" if open_ else ""}><summary><span class="sw {s}"></span>'
                f'{LABEL[s]} ({len(its)})</summary><table>{rows}</table></details>')

    t, N = r["totals"], r["leaves"]
    pct = round(100 * t["done"] / N) if N else 0
    crit = " → ".join(lab(n) for n in r["critical_path"]) or "none"
    tiles = "".join(f'<div class="tile"><b>{v}</b><span>{k}</span></div>' for k, v in
                    [(f"done ({t['done']}/{N})", f"{pct}%"), ("left", N - t["done"]), ("in flight", t["flight"]),
                     ("ready", t["ready"]), ("blocked", t["blocked"])])
    legend = "".join(f'<span><span class="sw {s}"></span>{LABEL[s]}</span>' for s in STATES)
    notes = []
    if t["dropped"]:
        notes.append(f"{t['dropped']} closed as not planned or duplicate, left out of the counts")
    if r["landing"]:
        notes.append("Open with nothing left below (landing work): " + ", ".join(lab(n) for n in r["landing"]))
    if r["external_blockers"]:
        notes.append("Open blockers outside this graph: " + ", ".join(lab(n) for n in r["external_blockers"]))
    for m in r["manual_close"]:
        if m["due"]:
            notes.append(f"Parent blocker {lab(m['issue'])} is still open and blocks "
                         f"{', '.join(lab(x) for x in m['gates'])}; everything left below it is in flight")
    notes += [lab.text(x) for x in r["pr_hazards"] + r["warnings"]]
    notes_html = "".join(f"<li>{html.escape(n)}</li>" for n in notes)
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Issue {html.escape(lab(r["root"]))} Progress</title>
<style>
:root{{--fg:var(--foreground,#191919);--bg:var(--background,#fff);--fg2:var(--muted-foreground,#666);--grid:var(--border,#e6e6e6);--done:#257de0;--flight:#f47230;--ready:#00b894;--blocked:#f2a600}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--fg:var(--foreground,#efefef);--bg:var(--background,#191919);--fg2:var(--muted-foreground,#9c9c9c);--grid:var(--border,#333);--done:#338ced;--flight:#e76624;--ready:#00a888;--blocked:#d28e05}}}}
:root[data-theme=dark]{{--fg:var(--foreground,#efefef);--bg:var(--background,#191919);--fg2:var(--muted-foreground,#9c9c9c);--grid:var(--border,#333);--done:#338ced;--flight:#e76624;--ready:#00a888;--blocked:#d28e05}}
body{{margin:0;font-size:14px;line-height:1.4;color:var(--fg)}}
h1{{font-size:18px;margin:0 0 4px}} h3{{font-size:13px;color:var(--fg2);text-transform:uppercase;letter-spacing:.04em;margin:18px 0 6px}}
.sub{{color:var(--fg2);font-size:12px}} ul{{font-size:12.5px;color:var(--fg2);padding-left:18px}}
.tiles{{display:flex;gap:24px;flex-wrap:wrap;margin:12px 0}} .tile b{{display:block;font-size:26px}} .tile span{{color:var(--fg2);font-size:12px}}
.legend{{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--fg2)}}
.sw{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
.row{{display:grid;grid-template-columns:minmax(120px,300px) 1fr 44px;gap:10px;align-items:center;margin:3px 0}}
.name{{font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}} .num{{font-size:12px;color:var(--fg2);text-align:right;font-variant-numeric:tabular-nums}}
.bar{{display:flex;gap:2px;height:14px}} .seg{{border-radius:4px;min-width:4px}} .seg:hover{{opacity:.8}}
.done{{background:var(--done)}} .flight{{background:var(--flight)}} .ready{{background:var(--ready)}} .blocked{{background:var(--blocked)}}
summary{{cursor:pointer;font-size:13px;font-weight:600;margin:12px 0 6px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}} td{{border-top:1px solid var(--grid);padding:4px 6px;vertical-align:top}} td:first-child{{white-space:nowrap;color:var(--fg2)}} td:last-child{{color:var(--fg2)}}
#tip{{position:fixed;pointer-events:none;background:var(--fg);color:var(--bg);font-size:12px;padding:6px 8px;border-radius:6px;white-space:pre;display:none;max-width:90vw;overflow:hidden}}
@media(max-width:560px){{.row{{grid-template-columns:1fr 40px}} .name{{grid-column:1/3}}}}
</style></head><body>
<h1>{html.escape(lab(r["root"]))} {html.escape(r["title"])}</h1>
<div class="sub">Leaf issues (sub-issues with no children of their own) · {generated}</div>
<div class="tiles">{tiles}</div>
<div class="legend">{legend}</div>
{body}
<h3>Critical path ({len(r["critical_path"])} serial issues)</h3><div style="font-size:12.5px">{crit}</div>
{f"<ul>{notes_html}</ul>" if notes_html else ""}
<h2 style="font-size:16px;margin-top:24px">What's left</h2>
{table("flight", True)}{table("ready")}{table("blocked")}
<div id="tip"></div>
<script>const t=document.getElementById('tip');document.querySelectorAll('.seg').forEach(e=>{{e.onmousemove=v=>{{t.textContent=e.dataset.tip;t.style.display='block';t.style.left=Math.min(v.clientX+12,innerWidth-t.offsetWidth-8)+'px';t.style.top=(v.clientY+14)+'px'}};e.onmouseleave=()=>t.style.display='none'}})</script>
</body></html>'''


def summary(r, lab):
    t, N = r["totals"], r["leaves"]
    lines = [f"{lab(r['root'])} {r['title']} [{r['root_state']}]",
             f"{t['done']}/{N} leaves done ({round(100 * t['done'] / N) if N else 0}%): "
             f"{t['flight']} in flight, {t['ready']} ready, {t['blocked']} blocked"
             + (f"; {t['dropped']} dropped (not planned/duplicate)" if t["dropped"] else "")]
    for grp in r["groups"]:
        for row in grp["rows"]:
            c = row["counts"]
            tot = sum(len(c[s]) for s in STATES)
            if len(c["done"]) < tot:
                lines.append(f"  {lab(row['issue'])} {short(row['title'], 50)}: {len(c['done'])}/{tot}")
    lines.append("Critical path: " + (" → ".join(lab(n) for n in r["critical_path"]) or "none"))
    for s, label in (("flight", "In flight"), ("ready", "Start next")):
        top = [i for i in r["open"] if i["status"] == s and i["unlocks"]][:5]
        if top:
            lines.append(f"{label}, by issues unlocked: " + ", ".join(f"{lab(i['issue'])} ({i['unlocks']})" for i in top))
    if r["landing"]:
        lines.append("Open with nothing left below: " + ", ".join(lab(n) for n in r["landing"]))
    if r["external_blockers"]:
        lines.append("Open blockers outside the graph: " + ", ".join(lab(b) for b in r["external_blockers"]))
    for m in r["manual_close"]:
        if m["due"]:
            left = ", ".join(lab(x) for x in m["open_below"]) or "nothing"
            lines.append(f"Parent blocker: {lab(m['issue'])} is still open and blocks "
                         f"{', '.join(lab(x) for x in m['gates'])}; left below it: {left} (in flight)")
    lines += [f"PR: {lab.text(h)}" for h in r["pr_hazards"]]
    lines += [f"Warning: {lab.text(w)}" for w in r["warnings"]]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="issue number, or OWNER/NAME#N")
    ap.add_argument("--repo", help="OWNER/NAME (default: current gh repo)")
    ap.add_argument("--out", default=str(Path.home() / ".cache/issue-progress"), help="output directory")
    ap.add_argument("--note", action="append", default=[], metavar="N=TEXT",
                    help="mark leaf issue N in flight with TEXT (e.g. a running agent with no PR yet)")
    a = ap.parse_args(argv)
    m = re.fullmatch(r"(?:([\w.-]+/[\w.-]+))?#?(\d+)", a.root.strip())
    if not m:
        ap.error("ROOT must be an issue number or OWNER/NAME#N")
    repo = m.group(1) or a.repo
    if not repo:
        p = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
                           capture_output=True, text=True)
        if p.returncode != 0:
            ap.error("not inside a GitHub repo; pass --repo OWNER/NAME")
        repo = p.stdout.strip()
    owner, name = repo.split("/")
    notes = {}
    for n in a.note:
        k, sep, v = n.partition("=")
        km = re.fullmatch(r"(?:([\w.-]+/[\w.-]+))?#?(\d+)", k.strip())
        if not sep or not km:
            ap.error(f"--note must look like N=TEXT, got {n!r}")
        notes[f"{km.group(1) or repo}#{km.group(2)}"] = v.strip() or "in flight"
    root, g = fetch_tree(owner, name, int(m.group(2)))
    closers, default_branch = open_pr_closers(owner, name)
    r = analyse(g, root, closers, notes, default_branch)
    generated = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    r["generated_at"] = generated
    lab = make_label(repo)
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    stem = f"issue-{root.replace('/', '-').replace('#', '-')}"
    (out / f"{stem}.json").write_text(json.dumps(r, indent=1))
    (out / f"{stem}.html").write_text(render_html(r, g, lab, generated))
    print(summary(r, lab))
    print(f"\nWrote {out / stem}.html and .json")


if __name__ == "__main__":
    main()
