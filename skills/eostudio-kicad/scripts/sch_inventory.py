#!/usr/bin/env python3
"""Inventory the components of a KiCad schematic (.kicad_sch).

Reads the S-expression schematic directly (no KiCad needed) and prints
one line per symbol: reference, value, footprint, datasheet.

Usage:
    sch_inventory.py board/main.kicad_sch
    sch_inventory.py board/main.kicad_sch --json

Exit codes: 0 on success; 2 if the file cannot be parsed (never guess).
"""
import json
import re
import sys


def parse_sexp(text):
    """Minimal S-expression parser for KiCad schematics."""
    tokens = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', text)
    stack = []
    root = []
    cur = root
    for tok in tokens:
        if tok == '(':
            node = []
            cur.append(node)
            stack.append(cur)
            cur = node
        elif tok == ')':
            if not stack:
                raise ValueError("unbalanced parens")
            cur = stack.pop()
        else:
            cur.append(tok.strip('"'))
    if stack:
        raise ValueError("unbalanced parens")
    return root


def placed_symbols(root):
    """The symbols on the sheet; lib_symbols only holds their definitions."""
    return [child for sheet in root if sheet[:1] == ['kicad_sch']
            for child in sheet if isinstance(child, list) and child[:1] == ['symbol']]


def unit_of(symbol):
    for child in symbol:
        if isinstance(child, list) and child[:1] == ['unit']:
            return child[1]
    return "1"


def prop(symbol, name):
    for child in symbol:
        if isinstance(child, list) and child[:2] == ['property', name]:
            for grand in child[2:]:
                if isinstance(grand, str):
                    return grand
    return ""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    as_json = '--json' in sys.argv[1:]
    if not args:
        print("usage: sch_inventory.py <schematic.kicad_sch> [--json]", file=sys.stderr)
        return 2
    path = args[0]
    try:
        text = open(path, encoding='utf-8').read()
    except OSError as e:
        print(f"error: cannot read {path}: {e}", file=sys.stderr)
        return 2
    try:
        sexp = parse_sexp(text)
    except ValueError as e:
        print(f"error: cannot parse {path}: {e}", file=sys.stderr)
        return 2
    symbols = placed_symbols(sexp)
    rows = []
    units = {}
    for sym in symbols:
        ref = prop(sym, "Reference")
        if not ref or ref.startswith("#"):
            continue
        # Each unit of a part (the gates of one IC) is its own symbol with the
        # same reference. Two symbols with the same unit are two parts, and so
        # are parts that have no number yet ("R?").
        seen = units.setdefault(ref, set())
        unit = unit_of(sym)
        if seen and unit not in seen and not ref.endswith("?"):
            seen.add(unit)
            continue
        seen.add(unit)
        rows.append({
            "reference": ref,
            "value": prop(sym, "Value"),
            "footprint": prop(sym, "Footprint"),
            "datasheet": prop(sym, "Datasheet"),
        })
    rows.sort(key=lambda r: r["reference"])
    if as_json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['reference']:8s} {r['value']:24s} {r['footprint']:40s} {r['datasheet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
