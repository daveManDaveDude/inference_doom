"""Extract both local kits and test the Windows launcher and offline checks."""
import json
from pathlib import Path
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from kernel3 import DIGEST, ROOT, require


def unpack(suffix, dest):
    with ZipFile(ROOT / f"prime-record-{suffix}.zip") as archive:
        require(archive.testzip() is None, suffix)
        for name in archive.namelist():
            require((dest / name).resolve().is_relative_to(dest.resolve()), name)
        archive.extractall(dest)


def main():
    with TemporaryDirectory(dir=ROOT, prefix="check-") as tmp:
        root = Path(tmp)
        src = root / "src"
        win = root / "win"
        unpack("source", src)
        unpack("windows", win)
        for script in ("report.py", "audit_record.py"):
            sp.run([sys.executable, src / "benchmarks/prime-record" / script], cwd=src, check=True)
        standalone = "astra3-sieve.exe"
        require((win / standalone).read_bytes() ==
                (src / "build/prime-record/windows" / standalone).read_bytes(), standalone)
        sp.run([win / standalone], cwd=win, check=True)
        run = sp.run(["cmd.exe", "/d", "/c", "race.cmd"], cwd=win, text=True, input="\n",
                     capture_output=True, timeout=120)
        print(run.stdout, flush=True)
        require(run.returncode == 0, run.stderr or run.stdout)
        logs = list(win.glob("challenge-*.jsonl"))
        require(len(logs) == 1, "Launcher log")
        header, *rows = [json.loads(line) for line in logs[0].read_text().splitlines()]
        require(header["manifest"]["kernels"]["astra3"] == DIGEST and header["rounds"] == 2,
                "Wrong package")
        require([(row["round"], row["name"]) for row in rows] ==
                [(0, "astra3"), (0, "astra2"), (1, "astra2"), (1, "astra3"),
                 (2, "astra3"), (2, "astra2")], "Wrong launch order")
        require(all(row["validation"].endswith("validated=yes") for row in rows), "Validation")
        print("Extracted programs, launcher, reports, hashes and standalone rebuild passed.")


if __name__ == "__main__":
    main()
