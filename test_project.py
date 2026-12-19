import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluate import silhouette
from prepare import words, body
from worker import mapper, reduce_sorted
from run import train
from jobs import parse


class ProjectTests(unittest.TestCase):
    def test_resume(self):
        points = {str(i): {"x": i} for i in [0, 2, 8, 10]}
        with tempfile.TemporaryDirectory() as tmp:
            part, full = Path(tmp)/"part", Path(tmp)/"full"
            train(points, ["0", "10"], part, 1)
            train(points, ["0", "10"], part, 5, resume=True)
            train(points, ["0", "10"], full, 5)
            for name in ["centers.json", "assignments.json"]:
                self.assertEqual((part/name).read_bytes(), (full/name).read_bytes())
            with (part/"history.csv").open() as f:
                self.assertEqual([r["iteration"] for r in csv.DictReader(f)], ["1", "2"])

    def test_job_counters(self):
        log = """packageJobJar:
Streaming Command Failed!
packageJobJar:
2026-12-19 10:00:00,100 INFO mapreduce.Job: Running job: job_1_1
2026-12-19 10:00:04,500 INFO mapreduce.Job: Job job_1_1 completed successfully
Launched map tasks=2
Map input records=10000
CPU time spent (ms)=311
HDFS: Number of bytes read=1000
HDFS: Number of bytes written=200
Failed Shuffles=0
Output directory: /user/abc/A/labels"""
        job, = parse(log)
        self.assertEqual((job["seconds"], job["reduces"], job["records"]), (4.4, 0, 10000))
        with self.assertRaises(ValueError):
            parse(log.replace("Map input records", "no data"))

    def test_word_boundaries(self):
        self.assertEqual(words("C++ C# .NET node.js ASP.NET"), ["c++","c#",".net","node.js","asp.net"])
        self.assertEqual(body("<pre>secret\ncode</pre><p>mysql</p>"), ["mysql"])

    def test_streaming(self):
        script = str(Path(__file__).resolve().with_name("worker.py"))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/"centers.json").write_text('[{"x":0},{"x":10}]')
            def job(action, data):
                return subprocess.check_output([sys.executable, script, action], input=data,
                                               cwd=tmp, text=True)
            data = "".join('%d\t{"x":%d}\n' % (i, i) for i in [8, 2, 10, 0])
            output = job("reduce", "".join(sorted(job("map", data).splitlines(True))))
            self.assertEqual([json.loads(line.split("\t")[1])[2]["x"]
                              for line in output.splitlines()], [1, 9])
            self.assertEqual(len(job("final", data).splitlines()), 4)

    def test_silhouette(self):
        self.assertAlmostEqual(silhouette([{"x":1}]*2+[{"y":1}]*2, [0,0,1,1]), 1)

    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            with (raw/"Questions.csv").open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow("Id CreationDate ClosedDate Score Title Body".split())
                for i in range(12):
                    t = ["python","mysql"][i%2]
                    w.writerow([i, 2013+i%3, "NA", 1, t, "<p>"+t+"\nexample</p>"])
            (raw/"Tags.csv").write_text("Id,Tag\n"+"".join("%d,hidden\n"%i for i in range(12)))
            out = raw/"run"
            subprocess.run([sys.executable, "run.py", "--raw", tmp, "--out", str(out),
                            "--size", "12", "--k", "2"], check=True)
            self.assertNotIn("hidden", (out/"input/idf.json").read_text())
            for mode in "AB":
                result = json.loads((out/"local"/mode/"assignments.json").read_text())
                self.assertEqual(set(result), set(map(str, range(12))))
            self.assertTrue((out/"local/comparison.csv").exists())


if __name__ == "__main__":
    unittest.main()
