"""Prepare sparse, paired inputs. No access to tags or cluster labels."""
from collections import Counter
import json
from pathlib import Path
import math
import subprocess
import random
import argparse
import csv

from run import read
from evaluate import load
from prepare import vector

BASE = Path("runs/extended/input")
REF = Path("runs/refined/k8/input")
OUT = Path("runs/analysis")


def features(rows, keep):
    def grams(tokens):
        return tokens + [" ".join(p) for p in zip(tokens, tokens[1:])]
    df = Counter()
    docs = []
    for _, _, _, title, body in rows:
        h = grams([w for w in title if w in keep] or title)
        b = grams([w for w in body if w in keep])
        df.update(set(h+b))
        docs.append((h, b))
    idf = {w: 1+math.log((len(rows)+1)/(n+1)) for w,n in df.items() if n>=10 or " " not in w}
    for h,b in docs:
        yield [vector([w for w in tokens if w in idf], idf) for tokens in (h, 3*h+b)]


def sparse(filename, groups):
    vocab = {}
    with (OUT/filename).open("w", encoding="ascii") as f:
        for group in groups:
            line = [[[vocab.setdefault(w, len(vocab)), v] for w,v in vec.items()] for vec in group]
            print(json.dumps(line, separators=(",", ":")), file=f)


def prepare():
    OUT.mkdir(exist_ok=True)
    rows = [json.loads(line) for line in (BASE/"clean.jsonl").read_text(encoding="utf8").splitlines()]
    ids = [r[0] for r in rows]
    data = dict(questions=[[i, year, title] for i, year, title, _, _ in rows],
                lengths=[[len(r[3]), len(r[4])] for r in rows],
                sample=rows[0], terms=Counter(w for r in rows for w in r[3]).most_common(12),
                indices=random.Random(27).sample(range(len(rows)), min(1000,len(rows))))
    (OUT/"meta.json").write_text(json.dumps(data), encoding="utf8")
    for label, source in [("base", BASE), ("filtered", REF)]:
        for mode in "AB":
            dataset = read(source/(mode+".tsv"))
            sparse(label+mode+".jsonl", ([dataset[i]] for i in ids))
    sparse("paired.jsonl", features(rows, set(load(REF/"recipe.json")["keep"])))


def audit(tag_file):
    # Join only after every model has finished fitting.
    data = load(OUT/"study.json")
    ids = [r[0] for r in data["questions"]]
    tags = {i:set() for i in ids}
    with tag_file.open(encoding="latin1", newline="") as f:
        for i, tag in csv.reader(f):
            if i in tags and tag:
                tags[i].add(tag)
    coverage = sum(bool(v) for v in tags.values())
    if coverage == 0:
        raise ValueError("Tags do not match sample IDs")
    trials = data["study"]["trials"]
    labels = load(OUT/"memberships.json")
    for metrics, clusters in zip(trials, labels, strict=True):
        counts = [Counter() for _ in range(metrics["k"])]
        for i, cluster in zip(ids, clusters, strict=True):
            counts[cluster].update(tags[i])
        metrics["tag_coverage"] = coverage/len(ids)
        metrics["dominant_tag_share"] = sum(max(c.values(), default=0) for c in counts)/coverage
    with (OUT/"svd-sweep.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=trials[0].keys())
        writer.writeheader()
        writer.writerows(trials)
    (OUT/"study.json").write_text(json.dumps(data, separators=(",",":")), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    prepare()
    subprocess.run(["node", "study.cjs"], check=True)
    audit(args.raw/"Tags.csv")

