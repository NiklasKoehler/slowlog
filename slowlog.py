#!/usr/bin/env python3
"""Summarise a MySQL slow query log: which queries cost the most time."""

import re
import sys
from collections import defaultdict

QUERY_TIME = re.compile(r"^# Query_time: ([\d.]+)\s+Lock_time: ([\d.]+)\s+"
                        r"Rows_sent: (\d+)\s+Rows_examined: (\d+)")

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
    """Yield (query, seconds, rows_examined) for every entry in the log."""
    seconds = rows = None
    body = []

    for line in lines:
        if line.startswith("# Query_time:"):
            if body and seconds is not None:
                yield "".join(body).strip(), seconds, rows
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
        yield "".join(body).strip(), seconds, rows


def main(argv):
    path = argv[1] if len(argv) > 1 else None
    lines = open(path) if path else sys.stdin

    total = defaultdict(float)
    count = defaultdict(int)
    examined = defaultdict(int)

    sample = {}

    for query, seconds, rows in parse(lines):
        shape = normalise(query)
        total[shape] += seconds
        count[shape] += 1
        examined[shape] += rows
        sample.setdefault(shape, query)

    for shape in sorted(total, key=total.get, reverse=True)[:10]:
        print("%8.2fs  %5d calls  %10d rows  %s" % (
            total[shape], count[shape], examined[shape], shape[:100]))


if __name__ == "__main__":
    main(sys.argv)
