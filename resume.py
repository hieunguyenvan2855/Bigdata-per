"""Resume the interrupted branch using the last complete history row."""
import argparse
from pathlib import Path
from cluster import Cluster
from evaluate import evaluate, load
from run import read, train

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--raw", type=Path, required=True)
    args = p.parse_args()
    source, target = args.out/"input", args.out/"yarn"
    config = load(target/"config.json")
    if (target/"comparison.csv").exists():
        p.error("Already completed")
    remote = Cluster(source, target, resume=True)
    for mode in "AB":
        folder = target/mode
        if not (folder/"stats.json").exists():
            train(read(source/(mode+".tsv")), config["initial_ids"], folder,
                  config["limit"], remote, resume=(folder/"history.csv").exists())
    evaluate(source, target, args.raw/"Tags.csv")

