"""Build paired inputs using the original sampled IDs, then sweep K locally."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from prepare import vector

NOISE = set("""but so code following getting error tried trying use when will which other where
there then should because from into them could only also just some another me out up now
all these more was below above anyone know like working work possible problem way don
doesn ve has had what your about here would thanks question solution did something
same make after before first show want can cannot still been sure such its between
no than through one two different much seems any other however must currently looks
help example see else doing their right without able time line issue while simple""".split())


def build(source, dest):
    meta = json.loads((source/"sample.json").read_text())
    idf = json.loads((source/"idf.json").read_text())
    import math
    ceiling = 1 + math.log((meta["size"]+1)/11)
    kept = {t for t, weight in idf.items() if weight <= ceiling and t not in NOISE
            and (len(t) > 1 or t in {"r", "c"})}
    dest.mkdir(parents=True)
    for name in ["clean.jsonl", "sample.json", "idf.json"]:
        shutil.copyfile(source/name, dest/name)
    recipe = dict(keep=sorted(kept), title_weight=3, fallback_count=0)
    with (source/"clean.jsonl").open(encoding="utf8") as rows, \
            (dest/"A.tsv").open("w") as a, (dest/"B.tsv").open("w") as b:
        for line in rows:
            qid, _, _, title, desc = json.loads(line)
            head = [t for t in title if t in kept]
            if not head:
                head = title
                recipe["fallback_count"] += 1
            extra = [t for t in desc if t in kept]
            for f, tokens in [(a, head), (b, head*recipe["title_weight"]+extra)]:
                print(qid, json.dumps(vector(tokens, idf)), sep="\t", file=f)
    (dest/"recipe.json").write_text(json.dumps(recipe))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", type=Path, default=Path("runs/extended/input"))
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    p.add_argument("--out", type=Path, default=Path("runs/refined"))
    p.add_argument("--k", type=int, nargs="+", default=[8, 4, 12])
    args = p.parse_args()
    meta = json.loads((args.base/"sample.json").read_text())
    for k in args.k:
        root = args.out/("k%d" % k)
        build(args.base, root/"input")
        subprocess.run([sys.executable, "run.py", "--out", str(root), "--raw", str(args.raw),
                        "--size", str(meta["size"]), "--seed", str(meta["seed"]),
                        "--k", str(k), "--iterations", "60"], check=True)

