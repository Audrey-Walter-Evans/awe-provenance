"""awe-prov: small command line checks for the six provenance gates.

G1 look   search folders for a file by name part or sha256 (look before you download)
G2 hash   make a manifest of sha256 hashes, then verify copies against it
G3 map    check a page map (item, source label, volume, printed page, file page)
G6 gaps   check that every gap has an owner, a date, and a request
cite      print how to cite this tool

Nothing is deleted or overwritten. A manifest is only ever added to.
Exit code 0 = pass. Exit code 1 = a gate failed. Exit code 2 = bad usage.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import json
import os
import sys
from pathlib import Path

from . import __version__

CITE_TEXT = """Cite as Audrey Walter-Evans.

Walter-Evans, A. (2026). awe-provenance (Version {v}) [Computer software].
Zenodo. https://doi.org/10.5281/zenodo.24635595
Concept DOI (all versions): https://doi.org/10.5281/zenodo.24635594
ORCID: https://orcid.org/0009-0004-9108-3995

@software{{walterevans2026aweprov,
  author  = {{Walter-Evans, Audrey}},
  title   = {{awe-provenance}},
  year    = {{2026}},
  version = {{{v}}},
  doi     = {{10.5281/zenodo.24635595}},
  url     = {{https://github.com/Audrey-Walter-Evans/awe-provenance}},
  note    = {{ORCID 0009-0004-9108-3995. Concept DOI: 10.5281/zenodo.24635594}}
}}
"""


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _today() -> str:
    return _dt.date.today().isoformat()


def _walk(paths):
    for p in paths:
        p = Path(p)
        if p.is_dir():
            for root, _dirs, files in os.walk(p):
                for name in sorted(files):
                    yield Path(root) / name
        elif p.is_file():
            yield p
        else:
            print(f"WARN not found: {p}", file=sys.stderr)


# ---------- G2: manifest and verify ----------

def cmd_manifest(args) -> int:
    out = Path(args.output)
    rows = []
    known = set()
    if out.exists():
        if not args.append:
            print(f"STOP {out} already exists. Use --append to add new files. Nothing was changed.", file=sys.stderr)
            return 2
        rows = json.loads(out.read_text(encoding="utf-8"))["files"]
        known = {r["path"] for r in rows}
    added = 0
    for f in _walk(args.paths):
        rel = os.path.relpath(f, args.root) if args.root else str(f)
        if rel in known:
            print(f"SKIP already listed: {rel}")
            continue
        rows.append({"path": rel, "sha256": sha256_file(f), "bytes": f.stat().st_size, "added_on": _today()})
        added += 1
        print(f"ADD  {rel}")
    doc = {"tool": f"awe-prov {__version__}", "files": rows}
    out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"{added} added, {len(rows)} in manifest -> {out}")
    return 0


def cmd_verify(args) -> int:
    doc = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    root = Path(args.root) if args.root else Path(".")
    bad = 0
    for r in doc["files"]:
        p = root / r["path"]
        if not p.is_file():
            print(f"MISSING   {r['path']}")
            bad += 1
            continue
        got = sha256_file(p)
        if got == r["sha256"]:
            print(f"OK        {r['path']}")
        else:
            print(f"MISMATCH  {r['path']}  expected {r['sha256'][:12]}...  got {got[:12]}...")
            bad += 1
    if bad:
        print(f"G2 FAIL: {bad} problem(s). Stop and report. Do not change the manifest to fit.")
        return 1
    print("G2 PASS: all hashes match.")
    return 0


# ---------- G1: look first ----------

def cmd_look(args) -> int:
    needle = args.query.lower()
    is_hash = len(needle) >= 8 and all(c in "0123456789abcdef" for c in needle)
    hits = []
    for f in _walk(args.paths):
        if is_hash:
            try:
                if sha256_file(f).startswith(needle):
                    hits.append(f)
            except OSError:
                pass
        elif needle in f.name.lower():
            hits.append(f)
    for h in hits:
        print(f"FOUND  {h}")
    line = f"{_dt.datetime.now().isoformat(timespec='seconds')}\tquery={args.query}\tsearched={';'.join(map(str, args.paths))}\tfound={len(hits)}"
    if args.log:
        with open(args.log, "a", encoding="utf-8") as lf:
            lf.write(line + "\n")
        print(f"Logged to {args.log} (appended).")
    if not hits:
        print("G1 note: nothing found. Write that down. Then you may fetch it.")
    return 0


# ---------- G3: page map ----------

MAP_COLS = ["item_id", "source_label", "volume", "printed_page", "pdf_page"]


def cmd_pagemap(args) -> int:
    with open(args.csv, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        missing = [c for c in MAP_COLS if c not in (rd.fieldnames or [])]
        if missing:
            print(f"G3 FAIL: missing column(s): {', '.join(missing)}")
            return 1
        rows = list(rd)
    bad = 0
    offsets: dict[str, dict[int, int]] = {}
    seen = set()
    for i, r in enumerate(rows, start=2):
        for c in MAP_COLS:
            if not (r.get(c) or "").strip():
                print(f"line {i}: empty {c}")
                bad += 1
        if r["item_id"] in seen:
            print(f"line {i}: duplicate item_id {r['item_id']}")
            bad += 1
        seen.add(r["item_id"])
        try:
            off = int(r["pdf_page"]) - int(r["printed_page"])
            offsets.setdefault(r["volume"], {}).setdefault(off, 0)
            offsets[r["volume"]][off] += 1
        except (ValueError, TypeError):
            print(f"line {i}: pages must be whole numbers")
            bad += 1
    for vol, d in offsets.items():
        if len(d) > 1:
            print(f"WARN volume {vol}: more than one offset {dict(d)}. Check for inserts or plates, then write the offset rule in the map.")
    if bad:
        print(f"G3 FAIL: {bad} problem(s).")
        return 1
    print(f"G3 PASS: {len(rows)} row(s) checked.")
    return 0


# ---------- G6: gap log ----------

GAP_COLS = ["item_missing", "owner", "date_asked", "request"]


def cmd_gaps(args) -> int:
    with open(args.csv, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        missing = [c for c in GAP_COLS if c not in (rd.fieldnames or [])]
        if missing:
            print(f"G6 FAIL: missing column(s): {', '.join(missing)}")
            return 1
        rows = list(rd)
    bad = 0
    for i, r in enumerate(rows, start=2):
        for c in GAP_COLS:
            if not (r.get(c) or "").strip():
                print(f"line {i}: '{r.get('item_missing', '?')}' has no {c}")
                bad += 1
        d = (r.get("date_asked") or "").strip()
        if d:
            try:
                _dt.date.fromisoformat(d)
            except ValueError:
                print(f"line {i}: date_asked must look like 2026-11-28")
                bad += 1
    if bad:
        print(f"G6 FAIL: {bad} problem(s). Every gap needs an owner, a date, and a request.")
        return 1
    print(f"G6 PASS: {len(rows)} gap(s), all complete.")
    return 0


def cmd_cite(_args) -> int:
    print(CITE_TEXT.format(v=__version__))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="awe-prov", description=__doc__.split("\n\n")[0] + "\nBy Audrey Walter-Evans (ORCID 0009-0004-9108-3995).")
    p.add_argument("--version", action="version", version=f"awe-prov {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("manifest", help="G2: write sha256 manifest (never overwrites)")
    s.add_argument("paths", nargs="+")
    s.add_argument("-o", "--output", default="manifest.sha256.json")
    s.add_argument("--root", help="store paths relative to this folder")
    s.add_argument("--append", action="store_true", help="add new files to an existing manifest")
    s.set_defaults(fn=cmd_manifest)

    s = sub.add_parser("verify", help="G2: check files against a manifest")
    s.add_argument("manifest")
    s.add_argument("--root", help="folder the manifest paths are relative to")
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("look", help="G1: look first for a file by name part or sha256")
    s.add_argument("query")
    s.add_argument("paths", nargs="+")
    s.add_argument("--log", help="append a line to this log file")
    s.set_defaults(fn=cmd_look)

    s = sub.add_parser("pagemap", help="G3: check a page map CSV")
    s.add_argument("csv")
    s.set_defaults(fn=cmd_pagemap)

    s = sub.add_parser("gaps", help="G6: check a gap log CSV")
    s.add_argument("csv")
    s.set_defaults(fn=cmd_gaps)

    s = sub.add_parser("cite", help="print how to cite this tool")
    s.set_defaults(fn=cmd_cite)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
