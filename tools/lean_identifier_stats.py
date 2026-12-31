#!/usr/bin/env python3
"""Measure how readable a Lean source tree's names and comments are, e.g. to test obfuscation.

Written 2026-12-15 to check claims that the Alpöge–Anonymous–Claude Lean proofs (released via
Andrew Sutherland's page, https://math.mit.edu/~drew/alpoge-anon-claude/) were deliberately
obfuscated, by comparing them with an ordinary AI-written development (OpenAI's openai/math).

Reads `.lean` files only, as text; never builds or runs anything, so it is safe on untrusted code.
For each tree it reports:
  - files, lines, comment lines (`--` and block comments) and docstrings (`/-- ... -/`);
  - declarations (theorem/lemma/def/abbrev/structure/class/inductive/instance) and the share
    whose last name component is an opaque token like `w072955` or `M82827` (a letter and 4+
    digits);
  - module (file) names that are opaque tokens;
  - references to Mathlib-style dotted names (e.g. `Nat.Prime`, `Finset.sum`), a rough sign of
    how much the code builds on readable library vocabulary;
  - the most common readable declared names, and a few sample declarations.

Usage:
    lean_identifier_stats.py DIR [DIR ...] [--samples N]
"""
import argparse
import re
from collections import Counter
from pathlib import Path

DECL = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*"
                  r"(theorem|lemma|def|abbrev|structure|class|inductive|instance)\s+([^\s:({\[]+)",
                  re.M)
OPAQUE = re.compile(r"^[A-Za-z]\d{4,}$")
DOTTED = re.compile(r"\b([A-Z][A-Za-z0-9]*(?:\.[A-Za-z_][A-Za-z0-9_']*)+)")


def strip_comments(text):
    """Return (code_without_comments, comment_line_count, docstring_count)."""
    docstrings = len(re.findall(r"/--", text))
    block = re.findall(r"/-.*?-/", text, re.S)
    comment_lines = sum(b.count("\n") + 1 for b in block)
    code = re.sub(r"/-.*?-/", " ", text, flags=re.S)
    line_comments = re.findall(r"--[^\n]*", code)
    comment_lines += len(line_comments)
    code = re.sub(r"--[^\n]*", "", code)
    return code, comment_lines, docstrings


def scan(root, samples):
    files = sorted(Path(root).rglob("*.lean"))
    st = Counter()
    readable, dotted, examples = Counter(), Counter(), []
    for f in files:
        text = f.read_text(errors="replace")
        code, cl, ds = strip_comments(text)
        st["files"] += 1
        st["lines"] += text.count("\n") + 1
        st["comment_lines"] += cl
        st["docstrings"] += ds
        if OPAQUE.match(f.stem):
            st["opaque_modules"] += 1
        for kind, name in DECL.findall(code):
            last = name.split(".")[-1]
            st["decls"] += 1
            if OPAQUE.match(last):
                st["opaque_decls"] += 1
                if len(examples) < samples:
                    examples.append(f"{kind} {name}")
            else:
                readable[last] += 1
        for d in DOTTED.findall(code):
            if not OPAQUE.match(d.split(".")[0]):
                dotted[d] += 1
    return st, readable, dotted, examples


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], add_help=False)
    ap.add_argument("-h", "-?", "--help", action="help", help="show this help message and exit")
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--samples", type=int, default=5)
    args = ap.parse_args()
    for d in args.dirs:
        st, readable, dotted, examples = scan(d, args.samples)
        pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "n/a"
        print(f"== {d}")
        print(f"  files {st['files']:,} (opaque module names {pct(st['opaque_modules'], st['files'])}), "
              f"lines {st['lines']:,}")
        print(f"  comment lines {st['comment_lines']:,} ({pct(st['comment_lines'], st['lines'])} of lines), "
              f"docstrings {st['docstrings']:,}")
        print(f"  declarations {st['decls']:,}, opaque names {st['opaque_decls']:,} "
              f"({pct(st['opaque_decls'], st['decls'])})")
        print(f"  dotted library references {sum(dotted.values()):,}, distinct {len(dotted):,}; top: "
              + ", ".join(f"{k} {v}" for k, v in dotted.most_common(8)))
        print("  readable declared names (top): "
              + ", ".join(f"{k} {v}" for k, v in readable.most_common(10)))
        for e in examples:
            print(f"    e.g. {e}")


if __name__ == "__main__":
    main()
