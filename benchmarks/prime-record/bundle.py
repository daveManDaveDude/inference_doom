"""Bundle the native challenge and a separate reproducible source archive."""
import json
from zipfile import ZIP_DEFLATED, ZipFile

from kernel3 import DIGEST, HERE, PREV, ROOT, V1, previous, require
from prepare_record import OPEN, RACE, RUST, SRC, digest
from standalone3 import EXE, image

WIN = ROOT / "windows"
REPO = HERE.parents[1]
LICENSE = SRC / RUST / RACE / "LICENSE"


def archive(name, content):
    path = ROOT / name
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
        for filename, data in sorted(content.items()):
            z.writestr(filename, data)
    with ZipFile(path) as z:
        require(z.testzip() is None and len(z.namelist()) == len(content), name)
        for filename, data in content.items():
            require(z.read(filename) == data, filename)
    print(name, path.stat().st_size, "bytes", digest(path))


def programs():
    info = json.loads((WIN / "manifest.json").read_text())
    require(info["kernels"] == {"astra2": previous.DIGEST, "astra3": DIGEST}, "Kernel mismatch")
    require(EXE.read_bytes() == image(), "Standalone mismatch")
    files = [EXE, WIN / "manifest.json", OPEN / "race.py", HERE / "challenge.py",
             REPO / "COPYING.md", LICENSE]
    for name, expected in info["sha256"].items():
        exe = WIN / (name + ".exe")
        require(digest(exe) == expected, name)
        files.append(exe)
    content = {f.name: f.read_bytes() for f in files}
    content["race.cmd"] = (HERE / "race.cmd").read_text().replace("\n", "\r\n").encode("ascii")
    content["README.txt"] = (
        "Astra 3 | Five-second challenge on Windows x64\r\n\r\n"
        "Extract all files together. Double-click race.cmd to compare Astra 2 and Astra 3\r\n"
        "in both orders. Python 3.10+ is required. The default selects one worker per\r\n"
        "physical core. The program checks the binaries, verifies the results and writes\r\n"
        "a new JSONL log to this folder. One-second warm-ups are excluded.\r\n\r\n"
        "Single five-second trial of Astra 3 on the original eight cores\r\n"
        "    python challenge.py --workers 8 --solo --rounds 1\r\n"
        "Repeat the full 12-round comparison\r\n"
        "    python challenge.py --workers 8\r\n"
        "One standalone sieve without Python\r\n"
        "    .\\astra3-sieve.exe\r\n\r\n"
        "These binaries target the Ryzen 7 8700F. Astra 3 needs AVX2, AVX-512F/BW/VBMI2\r\n"
        "and BMI1/2. Both timed programs print Astra_w30. The log names and hashes\r\n"
        "distinguish them. The race uses CokieMiner's Rust timer and workers. See LICENSE\r\n"
        "and COPYING.md. The source and results are in prime-record-source.zip.\r\n"
        f"https://github.com/PlummersSoftwareLLC/Primes/tree/{info['commit']}/PrimeRust/solution_8\r\n"
    ).encode("ascii")
    archive("prime-record-windows.zip", content)


def sources():
    content = {"CokieMiner-LICENSE.txt": LICENSE.read_bytes()}
    for folder in (V1, OPEN, PREV, HERE):
        for f in folder.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix.lower() in {
                    ".c", ".h", ".rs", ".hex", ".cmd", ".ps1", ".py", ".json",
                    ".jsonl", ".md", ".txt", ".csv"}:
                content[f.relative_to(REPO).as_posix()] = f.read_bytes()
    for name in ("COPYING.md", "NOTICE.md"):
        content[name] = (REPO / name).read_bytes()
    content["README.txt"] = (
        "Astra 3 | Source, verification and raw measurements\r\n\r\n"
        "Start with benchmarks/prime-record/README.md. Extract the entire archive.\r\n"
        "The older experiments provide the two original kernels, reference tests,\r\n"
        "build scripts and the common Rust timer adapter.\r\n\r\n"
        "Offline checks with Python 3.10 or newer\r\n"
        "    python benchmarks/prime-record/report.py\r\n"
        "    python benchmarks/prime-record/audit_record.py\r\n"
    ).encode("ascii")
    archive("prime-record-source.zip", content)


if __name__ == "__main__":
    programs()
    sources()
