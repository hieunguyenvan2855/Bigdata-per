"""Read-only walkthrough of saved runs. No Hadoop or raw CSV required."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from worker import mapper, records

ROOT = Path(__file__).resolve().parent / "runs"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def table(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def review(root, suffix, qid, ids):
    target = root / "yarn"
    config = load(target / "config.json")
    jobs = table(ROOT / "analysis" / ("jobs-" + suffix + ".csv"))
    print("\n", root.relative_to(ROOT), "K =", config["k"], "seed =", config["seed"])
    for row in table(target / "comparison.csv"):
        m = row["mode"]
        folder = target / m
        history = table(folder / "history.csv")
        centers = load(folder / "centers.json")
        labels = load(folder / "assignments.json")
        local = load(root / "local" / m / "assignments.json")
        check(labels.keys() == local.keys() == ids, "ID mismatch")
        check(all(labels[i][0] == local[i][0] for i in ids), "Label mismatch")
        check(len(centers) == config["k"], "Center count mismatch")
        check(len(history) == int(row["iterations"]), "Iteration mismatch")
        stages = [j for j in jobs if j["mode"] == m]
        check([j["stage"] for j in stages] ==
              ["round-%02d" % (i+1) for i in range(len(history))] + ["labels"], "Job mismatch")
        check(all(int(j["records"]) == len(ids) for j in stages), "Record count mismatch")
        check(all(sum(json.loads(h["sizes"])) == len(ids) for h in history), "Lost samples")
        check(all(float(b["sse_before_update"]) <= float(a["sse_before_update"]) + 1e-6
                  for a, b in zip(history, history[1:])), "SSE increased")
        check((float(history[-1]["max_shift"]) < 1e-4) == (row["converged"] == "True"),
              "Convergence mismatch")
        with (root / "input" / (m+".tsv")).open(encoding="utf8") as f:
            v = next(v for i, v in records(f) if i == qid)
        _, (k, cost) = next(mapper([(qid, v)], centers, True))
        check(k == labels[qid][0] and abs(cost - labels[qid][1]) < 1e-8, "Prediction mismatch")
        profile = load(folder / "profiles.json")[k]
        sizes = Counter(v[0] for v in labels.values())
        check(all(sizes[p["cluster"]] == p["size"] for p in load(folder / "profiles.json")),
              "Profile size mismatch")
        print(f"  {m} | {len(history)} rounds + 1 labeling job | {len(ids)} matching IDs and labels")
        print(f"    {qid} -> cluster {k} | distance^2={cost:.6f} | size={sizes[k]}")
        print("    Top words:", ", ".join(w for w, _ in Counter(v).most_common(6)))
        print("    Top cluster tags:", profile["tags"][:3])
    print("  Confirmed jobs:", len(jobs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("id", nargs="?", default="16372430")
    args = parser.parse_args()
    with (ROOT / "extended/input/clean.jsonl").open(encoding="utf8") as f:
        titles = {r[0]: r[2] for r in map(json.loads, f)}
    if args.id not in titles:
        parser.error("ID outside sample. Try 16372430.")
    print(args.id, titles[args.id])
    review(ROOT / "extended", "extended", args.id, set(titles))
    review(ROOT / "refined/k8", "k8", args.id, set(titles))
    trials = table(ROOT / "analysis/svd-sweep.csv")
    expected = {(k, seed, m) for k in (4,6,8,10,12,15,20) for seed in (27,41,83) for m in "AB"}
    check(len(trials) == len(expected) and
          {(int(t["k"]), int(t["seed"]), t["mode"]) for t in trials} == expected, "Sweep mismatch")
    print("\nOK | 42 local SVD trials accounted for")
