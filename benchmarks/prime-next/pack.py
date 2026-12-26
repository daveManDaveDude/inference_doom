"""Bundle the Windows rematch, a standalone console program and reproducible sources."""
import json
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

from kernel import DIGEST, HERE, ROOT, V1, require
from prepare_next import COMMIT, KERNEL, OPEN, RUST, SRC, digest
from standalone import EXE, image

WINDOWS = ROOT/"windows"
DEST = ROOT/"rematch"


def archive(name, files, base, notes=None):
    path = ROOT/name
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
        for key, content in (notes or {}).items():
            z.writestr(key, content)
        for file in sorted(files):
            z.write(file, file.relative_to(base))
    with ZipFile(path) as z:
        require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())), name)
        for key, content in (notes or {}).items():
            require(z.read(key) == content, key)
        for f in files:
            require(z.read(f.relative_to(base).as_posix()) == f.read_bytes(), f)
    print(name, path.stat().st_size, "bytes", digest(path))


def windows_kit():
    man = json.loads((WINDOWS/"manifest.json").read_text())
    require(man["kernels"] == {"astra": KERNEL, "astra2": DIGEST} and man["commit"] == COMMIT,
            "Prepare the Windows build first")
    require(EXE.read_bytes() == image(), "Build the new standalone first")
    DEST.mkdir(parents=True, exist_ok=True)
    files = [WINDOWS/"manifest.json", EXE, OPEN/"race.py", HERE/"rematch.py",
             HERE.parents[1]/"COPYING.md",
             SRC/RUST/"cokieminer-sieve/LICENSE"]
    for name, expected in man["sha256"].items():
        f = WINDOWS/(name+".exe")
        require(digest(f) == expected, f)
        files.append(f)
    packaged = [shutil.copy2(f, DEST/f.name) for f in files]
    launcher = DEST/"race.cmd"
    launcher.write_bytes((HERE/"race.cmd").read_text().replace("\n", "\r\n").encode("ascii"))
    readme = DEST/"README.txt"
    readme.write_text(
        "Astra 2 | One million integers on a Ryzen 7 8700F\n\n"
        "Extract this folder before running it. These native x64 builds target this PC.\n"
        "The sieve uses AVX-512F/BW, AVX2 and BMI1/2. The Rust runner targets this Ryzen.\n\n"
        "Double-click race.cmd to run the original and new Astra builds in both orders.\n"
        "Python 3.10+ is required for the rematch. It takes about 67 seconds and saves a\n"
        "new timestamped log. Each trial checks the final output of every worker.\n"
        "Round zero warms up the programs. CPU 6 is the single-worker default.\n\n"
        "To add CokieMiner's tuned Rust entry and repeat all 12 rounds, run\n"
        "    python rematch.py --rust --workers 8 1 16\n"
        "To print the prime count, largest prime and sum once without Python, run\n"
        "    .\\astra2-sieve.exe\n\n"
        "The benchmark uses CokieMiner's Rust timer and command-line code (see LICENSE).\n"
        "The project licence is included in COPYING.md. The package contains no game data.\n"
        f"https://github.com/PlummersSoftwareLLC/Primes/tree/{COMMIT}/PrimeRust/solution_8\n"
        "The original and new Astra executables have the same output label. The runner\n"
        "distinguishes them by filename and checks their hashes before timing.\n"
        "Sources and raw scores are in the separate prime-next-source.zip archive.\n",
        encoding="ascii")
    archive("prime-next-windows.zip", packaged+[readme, launcher], DEST)


def source_kit():
    # All three experiments share the source pin, Rust adapter and Windows PE layout.
    sources = [p for folder in (V1, OPEN, HERE) for p in folder.rglob("*")
               if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() in {
                   ".c", ".h", ".rs", ".hex", ".cmd", ".ps1", ".py", ".json",
                   ".jsonl", ".md", ".txt", ".csv"}]
    sources.extend(HERE.parents[1]/f for f in ("COPYING.md", "NOTICE.md"))
    readme = (
        "Astra 2 | Prime sieve source and measurements\n\n"
        "Start with benchmarks/prime-next/README.md and RESULTS.md. Extract the whole\n"
        "archive before running scripts. The other two benchmark folders contain the\n"
        "original kernel, common tests, Rust harness and pinned source fetcher.\n\n"
        "Run these commands from this folder using Python 3.10 or newer.\n"
        "    python benchmarks/prime-next/report.py\n"
        "    python benchmarks/prime-next/audit.py --standalone\n\n"
        "The standalone build and offline checks need no Rust, Git or C toolchain.\n"
        "For timed builds see benchmarks/prime-next/REPRODUCE.md.\n"
    )
    archive("prime-next-source.zip", sources, HERE.parents[1],
            {"README.txt": readme.encode("ascii"),
             "CokieMiner-LICENSE.txt": (SRC/RUST/"cokieminer-sieve/LICENSE").read_bytes()})


if __name__ == "__main__":
    windows_kit()
    source_kit()
