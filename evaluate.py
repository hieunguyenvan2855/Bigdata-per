"""Post-training only. Tags never enter vectorization or clustering."""
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from math import sqrt

from worker import records


def silhouette(vectors, labels):
    # Unit vectors: disjoint pairs have distance sqrt(2).
    sizes = Counter(labels)
    if not 1 < len(sizes) < len(labels):
        return None
    index = defaultdict(list)
    for j, v in enumerate(vectors):
        for t, x in v.items():
            index[t].append((j, x))
    score = 0.
    for i, v in enumerate(vectors):
        own = labels[i]
        if sizes[own] == 1:
            continue
        dots = defaultdict(float)
        for t, x in v.items():
            for j, y in index[t]:
                if i != j:
                    dots[j] += x*y
        sums = {k: sqrt(2)*(n-(k == own)) for k, n in sizes.items()}
        for j, dot in dots.items():
            sums[labels[j]] += sqrt(max(0., 2-2*dot))-sqrt(2)
        a = sums[own]/(sizes[own]-1)
        b = min(sums[k]/sizes[k] for k in sizes if k != own)
        score += (b-a)/max(a, b, 1e-12)
    return score/len(labels)


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def evaluate(source, target, tag_path):
    config = load(target/"config.json")
    titles = {}
    with (source/"clean.jsonl").open(encoding="utf8") as f:
        for line in f:
            i, _, title, _, _ = json.loads(line)
            titles[i] = title
    tags = defaultdict(set)
    with tag_path.open(encoding="latin1", newline="") as f:
        for i, tag in csv.reader(f):
            if i in titles and tag:
                tags[i].add(tag)
    coverage = len(tags)
    ids = random.Random(config["seed"]).sample(list(titles), min(1000, len(titles)))
    summary = []
    for mode in "AB":
        folder = target/mode
        centers = load(folder/"centers.json")
        result = load(folder/"assignments.json")
        stats = load(folder/"stats.json")
        with (source/(mode+".tsv")).open(encoding="utf8") as f:
            vectors = dict(records(f))
        stats["silhouette"] = silhouette([vectors[i] for i in ids], [result[i][0] for i in ids])
        profiles = []
        hits = 0
        for k, c in enumerate(centers):
            members = [i for i in titles if result[i][0] == k]
            members.sort(key=lambda i: result[i][1])
            counts = Counter(t for i in members for t in sorted(tags.get(i, ())))
            hits += max(counts.values(), default=0)
            profiles.append(dict(cluster=k, size=len(members), keywords=Counter(c).most_common(10),
                                 tags=counts.most_common(10), examples=[(i, titles[i]) for i in members[:3]]))
        stats.update(tag_coverage=coverage/len(titles), dominant_tag_share=hits/coverage if coverage else None,
                     largest_share=max(p["size"] for p in profiles)/len(titles))
        (folder/"profiles.json").write_text(json.dumps(profiles, indent=2), encoding="utf8")
        summary.append(dict(mode=mode, **stats))
        print(summary[-1])
    with (target/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0])
        writer.writeheader()
        writer.writerows(summary)
