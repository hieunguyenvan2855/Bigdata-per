"""Fetch only the two StackSample files needed by this project."""
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

BASE = "https://www.kaggle.com/api/v1/datasets/download/stackoverflow/stacksample/"
FILES = {
    "Questions.csv": (1923682009, "93ffced91fd171f5ea59f8948f258c23414197a2d795392055f634204cfe66ee"),
    "Tags.csv": (65475836, "23da414be19702a835cfaed20d3ef58946575db877699e395fe52c20d73e0c06"),
}


def verify(path, size, digest):
    with path.open("rb") as stream:
        if path.stat().st_size != size or hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected size or SHA-256 for {path.name}")


def fetch(root):
    root.mkdir(parents=True, exist_ok=True)
    for name, (size, digest) in FILES.items():
        dest = root / name
        if dest.exists():
            verify(dest, size, digest)
            print("Already verified:", name)
            continue
        print("Downloading", name, flush=True)
        with tempfile.TemporaryDirectory(dir=root) as folder:
            archive = Path(folder) / "data.zip"
            candidate = Path(folder) / name
            request = Request(BASE + name, headers={"User-Agent": "StackSample-coursework/1.0"})
            with urlopen(request, timeout=120) as response, archive.open("wb") as out:
                shutil.copyfileobj(response, out, 1024 * 1024)
            with ZipFile(archive) as z:
                info = z.getinfo(name)
                if info.file_size != size:
                    raise ValueError(f"Unexpected dataset version for {name}")
                with z.open(info) as src, candidate.open("wb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
            verify(candidate, size, digest)
            if dest.exists():
                raise FileExistsError(dest)
            candidate.rename(dest)
            print("Verified:", dest, flush=True)


if __name__ == "__main__":
    try:
        fetch(Path(__file__).resolve().parent / "data" / "raw")
    except Exception as error:
        print(f"Download failed: {error}", file=sys.stderr)
        sys.exit("See README.md for manual download. Existing CSV files were kept.")
