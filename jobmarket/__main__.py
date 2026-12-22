"""python -m jobmarket build [--input data/raw/postings.csv] [--db jobmarket.db]
python -m jobmarket query top_skills"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .clean import clean
from .db import connect, load, named_queries, run


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="jobmarket")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="clean the raw CSV and load the database")
    b.add_argument("--input", type=Path, default=Path("data/raw/postings.csv"))
    b.add_argument("--db", type=Path, default=Path("jobmarket.db"))
    b.add_argument("--my-skills", default="", help="comma list, e.g. 'Python,SQL,Git'")
    q = sub.add_parser("query", help="run one named query from sql/analysis.sql")
    q.add_argument("name", nargs="?", help="query name; omit to list them")
    q.add_argument("--db", type=Path, default=Path("jobmarket.db"))
    args = p.parse_args(argv)

    if args.cmd == "build":
        if not args.input.exists():
            print(f"{args.input} not found. Run: python -m jobmarket.sample_data", file=sys.stderr)
            return 2
        tables = clean(pd.read_csv(args.input, dtype=str))
        mine = [s.strip() for s in args.my_skills.split(",") if s.strip()] or None
        counts = load(connect(args.db), tables, mine)
        print(f"Loaded {args.db}: " + ", ".join(f"{k}={v}" for k, v in counts.items())
              + f" (duplicates dropped: {tables.dropped_duplicates})")
        return 0

    if not args.name:
        print("\n".join(named_queries()))
        return 0
    with pd.option_context("display.width", 140, "display.max_columns", 20):
        print(run(connect(args.db), args.name).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
