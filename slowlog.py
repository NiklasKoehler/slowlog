#!/usr/bin/env python3
"""Summarise a MySQL slow query log: which queries cost the most time."""

import argparse
import re
import sys
from collections import defaultdict
from datetime import datetime

QUERY_TIME = re.compile(r"^# Query_time: ([\d.]+)\s+Lock_time: ([\d.]+)\s+"
                        r"Rows_sent: (\d+)\s+Rows_examined: (\d+)")
TIME = re.compile(r"^# Time: (\S+)")

STRING = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"")
NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")
IN_LIST = re.compile(r"\bIN\s*\([^)]*\)", re.IGNORECASE)
SPACE = re.compile(r"\s+")


def normalise(query):
    """Reduce a query to its shape, so the same statement with different
    values groups into one line. Same idea as pt-query-digest, less of it."""
    query = STRING.sub("?", query)
    query = IN_LIST.sub("IN (?)", query)
    query = NUMBER.sub("?", query)
    return SPACE.sub(" ", query).strip().rstrip(";")


def parse(lines):
    """Yield (when, query, seconds, rows_examined) for every entry."""
    when = seconds = rows = None
    body = []

    for line in lines:
        m = TIME.match(line)
        if m:
            when = parse_time(m.group(1))
            continue
        if line.startswith("# Query_time:"):
            if body and seconds is not None:
                yield when, "".join(body).strip(), seconds, rows
                body = []
            m = QUERY_TIME.match(line)
            if m:
                seconds, rows = float(m.group(1)), int(m.group(4))
            continue
        if line.startswith("#") or line.startswith("SET timestamp="):
            continue
        if seconds is not None:
            body.append(line)

    if body and seconds is not None:
        yield when, "".join(body).strip(), seconds, rows


def parse_time(value):
    """MySQL 8 writes RFC 3339 with a Z; 5.7 wrote its own thing. Only the
    first is worth supporting, the box that had the second is gone."""
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("logfile", nargs="?", help="slow log, or stdin")
    ap.add_argument("--top", type=int, default=10, metavar="N",
                    help="how many queries to show (default 10)")
    ap.add_argument("--since", metavar="YYYY-MM-DD",
                    help="ignore entries older than this")
    ap.add_argument("-v", "--verbose", action="store_true",
                    help="print one real query per group")
    args = ap.parse_args()

    since = datetime.strptime(args.since, "%Y-%m-%d") if args.since else None
    lines = open(args.logfile) if args.logfile else sys.stdin

    total = defaultdict(float)
    count = defaultdict(int)
    examined = defaultdict(int)
    sample = {}

    for when, query, seconds, rows in parse(lines):
        if since and when and when < since:
            continue
        shape = normalise(query)
        total[shape] += seconds
        count[shape] += 1
        examined[shape] += rows
        sample.setdefault(shape, query)

    for shape in sorted(total, key=total.get, reverse=True)[:args.top]:
        print("%8.2fs  %5d calls  %10d rows  %s" % (
            total[shape], count[shape], examined[shape], shape[:100]))
        if args.verbose:
            print("          %s\n" % sample[shape])


if __name__ == "__main__":
    main()
