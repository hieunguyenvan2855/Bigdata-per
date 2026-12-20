"""Build a private offline demo and a portable project from selected files."""
from pathlib import Path
import hashlib
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
DIST = ROOT/"dist"
SOURCE = """README.md HUONG_DAN_REVIEW.md BAT_DAU.md .gitignore
analytics.py check_dashboard.cjs cluster.py dashboard.py dashboard.template.html download_data.py
demo.py evaluate.py experiment.py explore.js jobs.py package-lock.json package.json
prepare.py release.py resume.py review.py run.py settings.example.json start.ps1
study.cjs test_project.py test_study.cjs verify.py worker.py""".split()


def results():
    for name in ("jobs-extended.csv", "jobs-k8.csv", "study.json", "svd-sweep.csv", "memberships.json"):
        yield ROOT/"runs/analysis"/name
    for name in ("real", "extended", "refined/k4", "refined/k8", "refined/k12"):
        base = ROOT/"runs"/name
        yield from (base/"input").glob("*.tsv")
        yield from (base/"input").glob("*.json")
        yield base/"input/clean.jsonl"
        for engine in ("local","yarn"):
            target = base/engine
            if not (target/"comparison.csv").is_file():
                continue
            for item in ("config.json","comparison.csv","hadoop.log","counters.log","resume-path.txt","hdfs.txt"):
                if (target/item).is_file():
                    yield target/item
            for mode in "AB":
                for item in ("centers.json","assignments.json","profiles.json","stats.json","history.csv",
                             "centers-0.json","centers-1.json"):
                    yield target/mode/item


def package(name, files):
    path = DIST/(name+".zip")
    tmp = path.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED, compresslevel=4) as archive:
        for file in files:
            archive.write(file, name+"/"+file.relative_to(ROOT).as_posix())
    with ZipFile(tmp) as archive:
        if archive.testzip():
            raise ValueError("ZIP validation failed")
    tmp.replace(path)
    print(path.name, path.stat().st_size)
    return hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name


if __name__ == "__main__":
    DIST.mkdir(exist_ok=True)
    demo = [ROOT/n for n in ["dashboard.html","Mo-Dashboard.cmd","DEMO.md"]]
    evidence = sorted((ROOT/"evidence").glob("[0-9][0-9]-*.png"))
    if len(evidence)!=8:
        raise ValueError("Expected eight screenshots in evidence/")
    sums = [package("StackSample-Demo",demo),
            package("StackSample-Project",demo+evidence+[ROOT/n for n in SOURCE]+list(results()))]
    (DIST/"SHA256SUMS.txt").write_text("\n".join(sums)+"\n", encoding="ascii")

