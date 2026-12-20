"""Export an offline dashboard. No remote scripts or server."""
import csv
import json
from pathlib import Path
from prepare import STOP
from evaluate import load
from worker import norm
from jobs import extract, log_path


def table(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def collect(root, engine, ids):
    target = root/engine
    source = root/"input"
    config = load(target/"config.json")
    recipe = source/"recipe.json"
    data = dict(config=config, meta=load(source/"sample.json"),
                recipe=load(recipe) if recipe.exists() else None)
    for row in table(target/"comparison.csv"):
        mode = row["mode"]
        folder = target/mode
        centers = load(folder/"centers.json")
        assignments = load(folder/"assignments.json")
        if assignments.keys() != set(ids):
            raise ValueError("Sample IDs differ")
        if engine == "yarn":
            local = load(root/"local"/mode/"assignments.json")
            if any(local[i][0] != assignments[i][0] for i in ids):
                raise ValueError("Local and Hadoop labels differ")
        data[mode] = dict(stats=row, centers=centers, norms=list(map(norm, centers)),
                          labels=[assignments[i][0] for i in ids],
                          profiles=load(folder/"profiles.json"), history=table(folder/"history.csv"))
    if engine == "yarn":
        data["jobs"] = extract(target, data, len(ids))
        data["interrupted"] = log_path(target).read_text(encoding="utf8",errors="replace").count("Streaming Command Failed!")
    return data


def export():
    base = Path("runs/extended")
    study = load(Path("runs/analysis/study.json"))
    ids = [r[0] for r in study["questions"]]
    runs = [collect(base, "yarn", ids)]
    idf = load(base/"input/idf.json")
    for root in sorted(Path("runs/refined").glob("k[0-9]*"), key=lambda p: int(p.name[1:])):
        if load(root/"input/idf.json") != idf:
            raise ValueError("IDF mismatch")
        for engine in ("local", "yarn"):
            if (root/engine/"comparison.csv").exists():
                runs.append(collect(root, engine, ids))
    data = json.dumps(dict(runs=runs, idf=idf, stop=sorted(STOP), analytics=study), separators=(",", ":"))
    template = Path("dashboard.template.html").read_text(encoding="utf8")
    extra = Path("explore.js").read_text(encoding="utf8")
    template = template.replace("/*EXPLORE*/", extra)
    Path("dashboard.html").write_text(template.replace("/*DATA*/", data.replace("<", r"\u003c")), encoding="utf8")


if __name__ == "__main__":
    export()

