"""Check the first YARN update against the local run on identical inputs."""
import json
import sys
from pathlib import Path

from worker import mapper, records


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def verify(root):
    local, yarn = root/"local", root/"yarn"
    if load(yarn/"config.json")["limit"] != 1:
        raise ValueError("Expected a one-round YARN run")
    for mode in "AB":
        if load(local/mode/"centers-0.json") != load(yarn/mode/"centers-0.json"):
            raise ValueError("Initial centers differ")
        expected = load(local/mode/"centers-1.json")
        actual = load(yarn/mode/"centers-1.json")
        if len(expected) != len(actual):
            raise ValueError("Center count differs")
        delta = max(abs(c.get(t, 0)-d.get(t, 0))
                    for c, d in zip(expected, actual) for t in c.keys() | d.keys())
        with (root/"input"/(mode+".tsv")).open(encoding="utf8") as stream:
            labels = dict(mapper(records(stream), expected, True))
        result = load(yarn/mode/"assignments.json")
        if labels.keys() != result.keys():
            raise ValueError("Missing or extra IDs")
        mismatch = sum(labels[i][0] != result[i][0] for i in labels)
        print(mode, "questions", len(labels), "max_center_error", delta, "different_labels", mismatch)
        if delta > 1e-10 or mismatch:
            raise ValueError("Local and Hadoop results differ")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
