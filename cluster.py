"""Submit one Hadoop Streaming job per iteration, then a map-only assignment."""
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from worker import records


class Cluster:
    def __init__(self, source, target, resume=False):
        home = Path(os.environ["HADOOP_HOME"])
        self.hadoop = str(home/"bin"/("hadoop.cmd" if os.name == "nt" else "hadoop"))
        self.jar = str(next((home/"share/hadoop/tools/lib").glob("hadoop-streaming-*.jar")))
        self.python = os.environ.get("WORKER_PYTHON", sys.executable if os.name == "nt" else "python3")
        self.base = "/user/" + os.environ.get("USERNAME", os.environ.get("USER", "student")) + "/question-ab/" + uuid.uuid4().hex
        self.log = target/"hadoop.log"
        if resume:
            self.base = (target/"hdfs.txt").read_text(encoding="utf8").strip()
            self.base_input = self.base
            self.base += "/resume-"+uuid.uuid4().hex
            (target/"resume-path.txt").write_text(self.base, encoding="utf8")
            return
        self.base_input = self.base
        (target/"hdfs.txt").write_text(self.base, encoding="utf8")
        if not any("hdfs://" in line for line in self.call("fs", "-df", "/", capture=True)):
            raise RuntimeError("Default filesystem must be HDFS")
        self.call("fs", "-mkdir", "-p", self.base)
        self.call("fs", "-put", str(source.resolve()), self.base+"/input")

    def call(self, *args, capture=False):
        with self.log.open("ab") as log:
            command = [self.hadoop, *args]
            if os.name == "nt" and "-files" in command:
                # cmd treats unquoted commas as batch argument delimiters.
                command = " ".join('"'+x+'"' if "," in x else subprocess.list2cmdline([x]) for x in command)
            result = subprocess.run(command, stdout=subprocess.PIPE if capture else log,
                                    stderr=log, check=True)
        if capture:
            return result.stdout.decode("utf8").splitlines()

    def job(self, folder, step, final):
        prefix = self.base+"/"+folder.name
        out = prefix + ("/labels" if final else "/round-%02d" % step)
        current = folder/"centers.json"
        shutil.copyfile(folder/("centers-%d.json" % (step-1)), current)
        worker = Path(__file__).with_name("worker.py")
        command = self.python+" worker.py "
        self.call("jar", self.jar, "-D", "mapreduce.framework.name=yarn",
                  "-D", "mapreduce.job.name=QuestionAB-"+folder.name+"-"+str(step),
                  "-D", "mapreduce.input.fileinputformat.split.maxsize=4194304",
                  "-D", "mapreduce.job.reduces="+("0" if final else "2"),
                  "-files", worker.resolve().as_uri()+","+current.resolve().as_uri(), "-input", self.base_input+"/input/"+folder.name+".tsv",
                  "-output", out, "-mapper", command+("final" if final else "map"),
                  "-reducer", "NONE" if final else command+"reduce")
        result = {}
        for key, value in records(self.call("fs", "-cat", out+"/part-*", capture=True)):
            if key in result:
                raise ValueError("Duplicate output key "+key)
            result[key] = value
        return result

    def upload(self, folder):
        self.call("fs", "-put", str(folder.resolve()), self.base+"/"+folder.name+"/model")
