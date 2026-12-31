#!/usr/bin/env python3
"""Find declarations in a Lean tree whose STATEMENTS depend only on external libraries.

Why: a verified Lean library is only safely reusable to the extent that the statements you
import do not drag in the source project's own definitions. A proof transplanted together
with 37,779 lines of homemade definitions replaces an auditable statement with an
unauditable one, which defeats the point of importing it.

Written 2026-12-30 to mine the anonymous GL(n) library (github.com/constantterm/gln, over
number fields) for lemmas usable by Deicyde/Langlands, which formalizes Jihao Liu's claimed
proof over function fields. Deicyde had already hand-picked two such lemmas (point counts and
spherical Whittaker functions); this looks for the rest mechanically.

Tiers, by what a declaration's STATEMENT closes over (its proof is not examined):
  A  only names external to the tree (Mathlib, core). Safe to lift: the statement means the
     same thing in any project built on the same library. For a theorem this looks at the
     statement before `:=`; for a definition it looks at the whole body, since importing a
     definition imports its meaning and not merely its type.
  B  reaches the tree's own definitions, but none of them is listed as opaque. Restate first.
  C  reaches a name given with --opaque. Do not import: these are the project's unaudited
     core notions, and importing them imports their meaning unchecked.

Known limits, both of which make tier A too generous, so treat it as a shortlist to check
and never as a verdict:
  * `variable` binders are not followed into their types. A statement using one may depend
    on a project-local type through it; `--clean` restricts to tier A declarations that use
    no file-level variable at all, which is the shortlist worth reading.
  * a name only resolves as local if it is declared in a tree that was scanned. Pass the
    whole repository, not a subdirectory, or references to the rest of it look external.

Reads `.lean` files as text only. It never builds or runs the tree, so it is safe on
untrusted sources. Name resolution is deliberately conservative: a statement identifier
counts as local if its dotted form OR its last component matches a declaration in the tree,
so declarations are over-classified towards B and C rather than under-classified towards A.

Usage:
    lean_import_candidates.py TREE [TREE ...] [--opaque NAME,NAME] [--tier A] [--grep PAT]
                              [--limit N] [--csv OUT] [-h | -? | --help]
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

DECL = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable|partial|unsafe|scoped)\s+)*"
    r"(theorem|lemma|def|abbrev|structure|class|inductive|instance)\s+([A-Za-z_][A-Za-z0-9_.'!?]*)",
    re.M)
NAMESPACE = re.compile(r"^\s*namespace\s+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
VARIABLE = re.compile(r"^\s*variable\s*(.+)$", re.M)
END = re.compile(r"^\s*end\b\s*([A-Za-z_][A-Za-z0-9_.']*)?", re.M)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_.']*")
KEYWORDS = {
    "theorem", "lemma", "def", "abbrev", "structure", "class", "inductive", "instance", "where",
    "fun", "let", "have", "show", "from", "match", "with", "do", "if", "then", "else", "by",
    "forall", "exists", "Prop", "Type", "Sort", "sorry", "this", "at", "in", "to", "and", "or",
    "not", "iff", "namespace", "end", "open", "variable", "variables", "section", "import",
    "deriving", "extends", "attribute", "set_option", "universe", "mutual", "example", "intro",
}


def strip_comments(text: str) -> str:
    text = re.sub(r"/-.*?-/", " ", text, flags=re.S)
    return re.sub(r"--[^\n]*", " ", text)


def statement_of(body: str) -> str:
    """The part of a declaration before its proof or value."""
    depth = 0
    for i, ch in enumerate(body):
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and body.startswith(":=", i):
            return body[:i]
    return body


def scan(trees):
    """Return (decls, order): decls[name] = {file, kind, statement, refs}."""
    decls = {}
    order = []
    for tree in trees:
        for path in sorted(Path(tree).rglob("*.lean")):
            try:
                raw = strip_comments(path.read_text(errors="replace"))
            except OSError:
                continue
            # track the namespace stack so declarations get their qualified names
            events = []
            for m in NAMESPACE.finditer(raw):
                events.append((m.start(), "ns", m.group(1)))
            for m in END.finditer(raw):
                events.append((m.start(), "end", m.group(1)))
            for m in DECL.finditer(raw):
                events.append((m.start(), "decl", (m.group(1), m.group(2), m.end())))
            # file-level `variable` binders: a statement using one may depend on a
            # project-local type through it, which the reference scan cannot see
            fvars = set()
            for m in VARIABLE.finditer(raw):
                head = m.group(1).split(":")[0]
                fvars |= {t for t in IDENT.findall(head) if t not in KEYWORDS}

            events.sort(key=lambda e: e[0])
            stack = []
            for pos, kind, payload in events:
                if kind == "ns":
                    stack.append(payload)
                elif kind == "end":
                    if stack:
                        stack.pop()
                else:
                    dkind, short, body_start = payload
                    # `theorem Foo.{u} ...` is a universe annotation, not part of the name
                    short = short.rstrip(".")
                    full = ".".join(stack + [short]) if stack else short
                    nxt = raw.find("\n\n", body_start)
                    body = raw[body_start: nxt if nxt > 0 else body_start + 4000]
                    # For a theorem the content is the statement before `:=`; for a
                    # definition the content IS the body, so importing it imports that.
                    stmt = statement_of(body) if dkind in ("theorem", "lemma") else body
                    refs = {t for t in IDENT.findall(stmt) if t not in KEYWORDS}
                    if full not in decls:
                        order.append(full)
                    decls[full] = {"file": str(path), "kind": dkind, "short": short,
                                   "ns": list(stack),
                                   "vars": sorted(refs & fvars),
                                   "statement": " ".join(stmt.split())[:400], "refs": refs}
    return decls, order


def classify(decls, opaque):
    """Assign a tier to every declaration, resolving references conservatively."""
    by_full = set(decls)

    def resolve(ref, ns):
        """Lean-style resolution: the full name, else the name inside an enclosing namespace.

        Matching on a bare last component instead, as an earlier version did, makes common
        tokens resolve to hundreds of unrelated declarations; on a tree of this size that
        alone turns the dependency graph nearly complete and taints everything.
        """
        if ref in by_full:
            return ref
        for i in range(len(ns), 0, -1):
            cand = ".".join(ns[:i] + [ref])
            if cand in by_full:
                return cand
        return None

    def local_targets(refs, ns):
        out = set()
        for r in refs:
            hit = resolve(r, ns)
            if hit:
                out.add(hit)
        return out

    local = {full: local_targets(d["refs"], d["ns"]) - {full} for full, d in decls.items()}
    # An opaque name may be given fully qualified or bare; bare matches every declaration
    # whose final component is that name, since that is how a reader would name it.
    opaque_full = set()
    for name in opaque:
        if name in by_full:
            opaque_full.add(name)
        opaque_full |= {f for f in by_full if f.split(".")[-1] == name}

    # Which declarations reach an opaque name? Search backwards from the opaque set over
    # the dependency graph, iteratively: these graphs are far too deep for recursion.
    rev = defaultdict(set)
    for name, deps in local.items():
        for dep in deps:
            rev[dep].add(name)
    taints = set(opaque_full)
    frontier = list(opaque_full)
    while frontier:
        cur = frontier.pop()
        for parent in rev.get(cur, ()):
            if parent not in taints:
                taints.add(parent)
                frontier.append(parent)

    tier = {}
    for full in decls:
        if not local[full]:
            tier[full] = "A"
        elif full in taints:
            tier[full] = "C"
        else:
            tier[full] = "B"
    return tier, local


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], add_help=False)
    ap.add_argument("-h", "-?", "--help", action="help", help="show this help message and exit")
    ap.add_argument("trees", nargs="+", help="directories of Lean sources")
    ap.add_argument("--opaque", default="",
                    help="comma-separated names whose dependents are tier C")
    ap.add_argument("--tier", help="only print this tier (A, B or C)")
    ap.add_argument("--clean", action="store_true",
                    help="tier A only, and only statements using no file-level variable")
    ap.add_argument("--grep", help="only declarations whose name or statement matches this regex")
    ap.add_argument("--limit", type=int, default=40, help="how many to print (default 40)")
    ap.add_argument("--csv", help="write every declaration and its tier to this CSV")
    a = ap.parse_args(argv)

    opaque = [x.strip() for x in a.opaque.split(",") if x.strip()]
    decls, order = scan(a.trees)
    tier, local = classify(decls, opaque)

    counts = defaultdict(int)
    for t in tier.values():
        counts[t] += 1
    print(f"declarations {len(decls)}  |  tier A {counts['A']}  tier B {counts['B']}  "
          f"tier C {counts['C']}", file=sys.stderr)

    clean = [f for f in order if tier[f] == "A" and not decls[f]["vars"]]
    print(f"of tier A, {len(clean)} use no file-level variable", file=sys.stderr)

    pat = re.compile(a.grep, re.I) if a.grep else None
    shown = 0
    for full in order:
        if a.clean and (tier[full] != "A" or decls[full]["vars"]):
            continue
        if a.tier and tier[full] != a.tier.upper():
            continue
        if pat and not (pat.search(full) or pat.search(decls[full]["statement"])):
            continue
        if shown >= a.limit:
            break
        d = decls[full]
        print(f"[{tier[full]}] {d['kind']:9} {full}")
        print(f"      {d['statement'][:220]}")
        shown += 1

    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["tier", "kind", "name", "file", "local_deps", "file_vars", "statement"])
            for full in order:
                d = decls[full]
                w.writerow([tier[full], d["kind"], full, d["file"],
                            len(local[full]), " ".join(d["vars"]), d["statement"]])
        print(f"wrote {a.csv}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
