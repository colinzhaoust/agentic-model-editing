"""Validate the catalog and print section counts."""

import argparse
from collections import Counter
import sys

try:
    from .catalog import (CONTROLS, NOT_IMPLEMENTED, ROOT, SECTIONS, builtin_components, load,
                          unknown_components)
except ImportError:
    from catalog import (CONTROLS, NOT_IMPLEMENTED, ROOT, SECTIONS, builtin_components, load,
                         unknown_components)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=ROOT / "papers.yaml")
    args = parser.parse_args()
    try:
        rows = load(args.path)
    except (ValueError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    registered = builtin_components()
    if registered is not None:
        unknown = unknown_components(rows, registered)
        if unknown:
            print("FAIL: in_this_repo names components that are not built in: " + "; ".join(unknown),
                  file=sys.stderr)
            return 1
    counts = Counter(row["section"] for row in rows)
    print(f"OK: {len(rows)} records")
    for section in SECTIONS:
        print(f"{section}: {counts[section]}")
    print(f"verified: {sum(row['verified'] for row in rows)}")
    print(f"start_here: {sum(row['start_here'] for row in rows)}")
    print(f"ours: {sum(bool(row.get('ours')) for row in rows)}")
    named = Counter(control for row in rows for control in row.get("controls", ()))
    print("controls named: " + ", ".join(f"{control} {named[control]}" for control in CONTROLS)
          + f"; none named in our summary {sum('controls' not in row for row in rows)}")
    pointers = sum(row["in_this_repo"] != NOT_IMPLEMENTED for row in rows)
    print(f"in_this_repo: {pointers} with components, {len(rows) - pointers} {NOT_IMPLEMENTED}"
          + ("" if registered is not None else " (framework not importable: names not checked)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
