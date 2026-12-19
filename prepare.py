"""Stream StackSample once. Only Questions.csv is read here."""
import csv
import html
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

STOP = set("a an the to is and or for my in it how do i this on with what of as at if not from by that be when can you are using have get there why does any am want would like need help please".split())
TOKEN = re.compile(r"(?<!\w)(?:[cf]#|c\+\+|\.net|[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*)")


def words(text):
    return [w for w in TOKEN.findall(text.lower()) if w not in STOP]


def body(text):
    text = re.sub(r"<pre\b[^>]*>.*?</pre>", " ", text, flags=re.I | re.S)
    text = html.unescape(re.sub("<[^>]+>", " ", text))
    return words(re.sub(r"https?://\S+", " ", text))[:100]


def sample(path, size, seed):
    rng = random.Random(seed)
    buckets = {str(y): [] for y in range(2013, 2016)}
    seen = Counter()
    csv.field_size_limit(10000000)
    with path.open(encoding="latin1", newline="") as stream:
        for row in csv.DictReader(stream):
            year = row["CreationDate"][:4]
            if year not in buckets or row["ClosedDate"] not in ("", "NA") or int(row["Score"]) < 0:
                continue
            title, desc = words(row["Title"]), body(row["Body"])
            if not title or not desc:
                continue
            seen[year] += 1
            limit = size // 3 + int(int(year)-2013 < size % 3)
            bucket = buckets[year]
            idx = len(bucket) if len(bucket) < limit else rng.randrange(seen[year])
            if idx < limit:
                item = (row["Id"], year, row["Title"], title, desc)
                bucket[idx:idx+1] = [item]
    return sum(buckets.values(), []), seen


def vector(tokens, idf):
    v = {t: n * idf[t] for t, n in Counter(tokens).items()}
    norm = math.sqrt(sum(x*x for x in v.values()))
    return {t: x/norm for t, x in v.items()}


def prepare(raw, dest, size, seed):
    dest.mkdir(parents=True, exist_ok=False)
    rows, seen = sample(raw / "Questions.csv", size, seed)
    if len(rows) != size or len({r[0] for r in rows}) != size:
        raise ValueError("Insufficient unique eligible questions per year")
    df = Counter(t for _, _, _, title, desc in rows for t in set(title+desc))
    idf = {t: 1+math.log((size+1)/(n+1)) for t, n in df.items()}
    meta = dict(size=size, seed=seed, eligible=seen, sampled=Counter(r[1] for r in rows))
    for name, value in [("sample", meta), ("idf", idf)]:
        (dest / (name+".json")).write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf8")
    with (dest/"clean.jsonl").open("w", encoding="utf8") as f:
        for row in rows:
            print(json.dumps(row), file=f)
    for mode in ("A", "B"):
        with (dest/(mode+".tsv")).open("w", encoding="utf8") as f:
            for qid, _, _, title, desc in rows:
                v = vector(title if mode == "A" else title+desc, idf)
                print(qid, json.dumps(v, separators=(",", ":")), sep="\t", file=f)
    print(meta, flush=True)
