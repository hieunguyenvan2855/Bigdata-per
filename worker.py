"""Hadoop Streaming entry point and shared local implementation."""
import json
import sys
from collections import Counter
from itertools import groupby


def norm(v):
    return sum(x*x for x in v.values())


def distance2(v, c, nv, nc):
    return max(0., nv + nc - 2*sum(x*c.get(t, 0.) for t, x in v.items()))


def records(lines):
    for line in lines:
        key, value = line.split("\t", 1)
        yield key, json.loads(value)


def mapper(rows, centers, final=False):
    norms = [norm(c) for c in centers]
    for qid, v in rows:
        nv = norm(v)
        cost, k = min((distance2(v, c, nv, norms[i]), i)
                      for i, c in enumerate(centers))
        if final:
            yield qid, [k, cost]
        else:
            yield str(k), [1, cost, v]


def reduce_sorted(rows):
    for key, group in groupby(rows, key=lambda pair: pair[0]):
        total = Counter()
        count = 0
        sse = 0.
        for _, (n, cost, v) in group:
            total.update(v)
            count += n
            sse += cost
        yield key, [count, sse, {t: x/count for t, x in total.items()}]


if __name__ == "__main__":
    rows = records(sys.stdin)
    if sys.argv[1] == "reduce":
        output = reduce_sorted(rows)
    else:
        with open("centers.json") as f:
            output = mapper(rows, json.load(f), sys.argv[1] == "final")
    for key, value in output:
        print(key, json.dumps(value, separators=(",", ":")), sep="\t")
