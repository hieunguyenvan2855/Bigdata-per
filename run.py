import argparse
import csv
import json
import random
import time
from pathlib import Path

from prepare import prepare
from worker import records, mapper, reduce_sorted, distance2, norm


def read(path):
    with path.open(encoding="utf8") as stream:
        return dict(records(stream))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True), encoding="utf8")


def initialize(a, b, k, seed):
    ids = list(a)
    random.Random(seed).shuffle(ids)
    chosen = []
    for i in ids:
        if all(a[i] != a[j] and b[i] != b[j] for j in chosen):
            chosen.append(i)
        if len(chosen) == k:
            return chosen
    raise ValueError("Too few distinct vectors")


def train(vectors, ids, folder, limit, remote=None, resume=False):
    step, elapsed = 0, 0.
    if resume:
        with (folder/"history.csv").open(newline="") as f:
            history = list(csv.DictReader(f))
        if history:
            step = int(history[-1]["iteration"])
            elapsed = float(history[-1]["elapsed_s"])
            shift = float(history[-1]["max_shift"])
        centers = json.loads((folder/("centers-%d.json" % step)).read_text())
    else:
        folder.mkdir()
        centers = [vectors[i] for i in ids]
        save(folder/"centers-0.json", centers)
    start = time.perf_counter()-elapsed
    with (folder/"history.csv").open("a" if resume else "w", newline="") as f:
        writer = csv.writer(f)
        if not resume:
            writer.writerow(["iteration", "sse_before_update", "max_shift", "sizes", "elapsed_s"])
        end = step if step and shift < 1e-4 else limit
        for step in range(step+1, end+1):
            if remote:
                groups = remote.job(folder, step, False)
            else:
                pairs = sorted(mapper(vectors.items(), centers), key=lambda p: p[0])
                groups = dict(reduce_sorted(pairs))
            updated = centers.copy()
            sizes = [0]*len(ids)
            for key, (n, _, c) in groups.items():
                sizes[int(key)] = n
                updated[int(key)] = c
            if sum(sizes) != len(vectors):
                raise RuntimeError("Lost input records")
            shift = max(distance2(c, d, norm(c), norm(d))**.5 for c, d in zip(centers, updated))
            centers = updated
            save(folder/("centers-%d.json" % step), centers)
            sse = sum(g[1] for g in groups.values())
            writer.writerow([step, sse, shift, sizes, time.perf_counter()-start])
            f.flush()
            print(folder.name, step, round(sse, 3), sizes, flush=True)
            if shift < 1e-4:
                break
    result = remote.job(folder, step+1, True) if remote else dict(mapper(vectors.items(), centers, True))
    if result.keys() != vectors.keys():
        raise RuntimeError("Invalid final IDs")
    save(folder/"centers.json", centers)
    save(folder/"assignments.json", result)
    save(folder/"stats.json", dict(seconds=time.perf_counter()-start, iterations=step,
                                  inertia=sum(x[1] for x in result.values()), converged=shift < 1e-4))
    if remote:
        remote.upload(folder)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    p.add_argument("--out", type=Path, default=Path("runs/experiment"))
    p.add_argument("--size", type=int, default=10000)
    p.add_argument("--seed", type=int, default=27)
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--iterations", type=int, default=15)
    p.add_argument("--engine", choices=["local", "yarn"], default="local")
    p.add_argument("--evaluate-only", action="store_true")
    args = p.parse_args()
    if not 2 <= args.k < args.size or args.iterations < 1:
        p.error("Require 2 <= k < size and iterations >= 1")
    source = args.out/"input"
    target = args.out/args.engine
    if not args.evaluate_only:
        if target.exists():
            p.error("Output exists. Choose another --out or use --evaluate-only")
        if not source.exists():
            prepare(args.raw, source, args.size, args.seed)
        meta = json.loads((source/"sample.json").read_text())
        if (meta["size"], meta["seed"]) != (args.size, args.seed):
            p.error("Sample parameters changed. Choose another --out")
        a, b = [read(source/(mode+".tsv")) for mode in "AB"]
        if a.keys() != b.keys() or len(a) != args.size:
            raise ValueError("Sample mismatch")
        ids = initialize(a, b, args.k, args.seed)
        target.mkdir()
        save(target/"config.json", dict(initial_ids=ids, k=args.k, limit=args.iterations,
                                        engine=args.engine, seed=args.seed))
        remote = None
        if args.engine == "yarn":
            from cluster import Cluster
            remote = Cluster(source, target)
        for mode, data in zip("AB", (a, b)):
            train(data, ids, target/mode, args.iterations, remote)
    from evaluate import evaluate
    evaluate(source, target, args.raw/"Tags.csv")


if __name__ == "__main__":
    main()
