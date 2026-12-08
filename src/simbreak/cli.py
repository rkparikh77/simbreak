"""Command line: simbreak list | run | report."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .cases import CASES


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="simbreak", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list the cases")
    r = sub.add_parser("run", help="run cases and write a JSON result")
    r.add_argument("cases", nargs="*", help="case names (default: all)")
    r.add_argument("--out", default="results/results.json")
    rp = sub.add_parser("report", help="write a Markdown report with plots from a JSON result")
    rp.add_argument("--results", default="results/results.json")
    rp.add_argument("--out", default="results/REPORT.md")
    a = p.parse_args(argv)

    if a.cmd == "list":
        for name, c in CASES.items():
            print(f"{name:24s} {c.title}")
        return 0
    if a.cmd == "run":
        unknown = [n for n in a.cases if n not in CASES]
        if unknown:
            print(f"unknown case(s): {', '.join(unknown)}. Try `simbreak list`.", file=sys.stderr)
            return 2
        from .runner import run, save
        result = run(a.cases)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        save(result, a.out)
        rec = [x for x in result["rows"] if x["recommended"] and x["passed"] is not None]
        print(f"{sum(x['passed'] for x in rec)} of {len(rec)} cases pass at the recommended "
              f"setting; wrote {a.out} ({len(result['rows'])} rows, {result['seconds']} s)")
        return 0
    from .report import write
    write(json.loads(Path(a.results).read_text()), a.out)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
