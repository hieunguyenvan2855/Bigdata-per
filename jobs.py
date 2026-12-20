"""Extract counters and execution intervals from Hadoop Streaming logs."""
import csv
import re
from datetime import datetime
from pathlib import Path

COUNTERS = {"maps": "Launched map tasks", "reduces": "Launched reduce tasks",
            "records": "Map input records", "shuffle": "Reduce shuffle bytes",
            "cpu_ms": "CPU time spent (ms)", "read": "HDFS: Number of bytes read",
            "written": "HDFS: Number of bytes written", "failed_shuffle": "Failed Shuffles"}


def parse(text):
    jobs = []
    for block in text.split("packageJobJar:"):
        if "Streaming Command Failed!" in block:
            continue
        start = re.search(r"(?m)^([\d-]+ [\d:,]+) .*?Running job: (job_\d+_\d+)", block)
        if not start:
            continue
        end = re.search(r"(?m)^([\d-]+ [\d:,]+) .*?Job "+start[2]+r" completed successfully", block)
        output = re.search(r"Output directory: .*/([AB])/(round-\d+|labels)", block)
        if not end or not output:
            raise ValueError("Missing success or output for "+start[2])
        times = [datetime.strptime(s, "%Y-%m-%d %H:%M:%S,%f") for s in (start[1], end[1])]
        job = dict(job=start[2], mode=output[1], stage=output[2],
                   seconds=round((times[1]-times[0]).total_seconds(), 3))
        for key, label in COUNTERS.items():
            value = re.search(r"(?m)^\s*"+re.escape(label)+r"=(\d+)", block)
            if not value and not (key in ("reduces", "shuffle") and output[2] == "labels"):
                raise ValueError("Counter unavailable: "+label)
            job[key] = int(value[1]) if value else 0
        jobs.append(job)
    if not jobs or len({j["job"] for j in jobs}) != len(jobs):
        raise ValueError("Missing or duplicate jobs")
    return jobs


def log_path(target):
    full = target / "hadoop.log"
    return full if full.exists() else target / "counters.log"


def extract(target, config, sample_size):
    jobs = parse(log_path(target).read_text(encoding="utf8", errors="replace"))
    for mode in "AB":
        stages = [j["stage"] for j in jobs if j["mode"] == mode]
        expected = ["round-%02d" % i for i in range(1, int(config[mode]["stats"]["iterations"])+1)]
        if stages != expected + ["labels"]:
            raise ValueError("Inconsistent Hadoop stages")
    if any(job["records"] != sample_size for job in jobs):
        raise ValueError("Unexpected Hadoop record count")
    out = Path("runs/analysis")/("jobs-"+target.parent.name+".csv")
    with out.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=jobs[0].keys())
        writer.writeheader()
        writer.writerows(jobs)
    return jobs

