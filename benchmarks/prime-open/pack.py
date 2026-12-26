"""Package the verified Windows rematch and a separate reproducible source archive."""
import json
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

from prepare import HERE, ROOT, SRC, RUST, COMMIT, KERNEL, digest

WIN = ROOT/"windows"
DEST = ROOT/"rematch"


def checked_files(directory):
    manifest = json.loads((directory/"manifest.json").read_text())
    if (manifest["commit"], manifest["kernel"]) != (COMMIT, KERNEL):
        raise ValueError("Verified Windows build required")
    files = [directory/"manifest.json"]
    for name in ("astra", "cokieminer-sieve", "verify"):
        path = directory/(name+".exe")
        if digest(path) != manifest["sha256"][name]:
            raise ValueError(f"Wrong Windows binary {path}")
        files.append(path)
    return files, manifest


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    files, standard = checked_files(WIN)
    files.extend([HERE/"race.py", SRC/RUST/"cokieminer-sieve/LICENSE"])
    entries = [shutil.copy2(file, DEST/file.name) for file in files]
    launcher = (HERE/"race.cmd").read_text().replace("\n", "\r\n")
    (DEST/"race.cmd").write_bytes(launcher.encode("ascii"))
    entries.append(DEST/"race.cmd")
    extra = ""
    challenger = WIN/"challengers/final"
    if (challenger/"manifest.json").is_file():
        tuned, manifest = checked_files(challenger)
        if standard["sha256"]["astra"] != manifest["sha256"]["astra"]:
            raise ValueError("The rematch must use the same Astra executable")
        (DEST/"tuned").mkdir(exist_ok=True)
        entries.extend(shutil.copy2(file, DEST/"tuned"/file.name) for file in tuned)
        other = launcher.replace("--quick", '--quick --directory "%~dp0tuned"')
        (DEST/"tuned.cmd").write_bytes(other.encode("ascii"))
        entries.append(DEST/"tuned.cmd")
        extra = ("For the fastest Rust build in our Windows qualifying trials, start tuned.cmd.\n"
                 "The original Rust source was built with " + manifest["tuning"]["rustflags"] + ".\n\n")
    readme = DEST/"README.txt"
    readme.write_text(
        "Astra versus CokieMiner on the Ryzen 7 8700F\n\n"
        "Extract this folder before double-clicking race.cmd. It uses the local Python 3.10+.\n"
        "This build targets the original Ryzen, with AVX-512F/BW, AVX2 and BMI1/2 enabled.\n"
        "Close heavy applications for a quieter rematch. The test takes about 67 seconds.\n\n"
        "Each binary rebuilds a sieve through one million on every pass. Round zero warms up\n"
        "the binaries. Two five-second rounds reverse the starting order. The launcher repeats\n"
        "this on CPU 6, one worker per core and all logical CPUs. It saves a fresh JSONL log.\n"
        "For a single worker count, try python race.py --quick --workers 8\n\n"
        + extra + "The Rust entry, its timer and its command-line code are by CokieMiner (see LICENSE).\n"
        f"https://github.com/PlummersSoftwareLLC/Primes/tree/{COMMIT}/PrimeRust/solution_8\n"
        "The Astra build adapts that runner to the original literal x86-64 sieve.\n"
        "Source and measurements are under benchmarks/prime-open in the Inference DOOM project.\n"
    )
    package = ROOT/"prime-open-windows.zip"
    with ZipFile(package, "w", ZIP_DEFLATED) as z:
        for file in entries+[readme]:
            z.write(file, file.relative_to(DEST))
    with ZipFile(package) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP check failed")
    print(package, digest(package))
    # The two experiments share a pinned fetcher and the original kernel.
    # Only include their sources and evidence, without toolchains or other projects.
    sources = ROOT/"prime-open-source.zip"
    with ZipFile(sources, "w", ZIP_DEFLATED) as z:
        for folder in (HERE, HERE.parent/"primes"):
            for path in sorted(folder.rglob("*")):
                if (path.is_file() and "__pycache__" not in path.parts and
                        path.suffix in {".c", ".h", ".rs", ".hex", ".cmd", ".ps1", ".py",
                                        ".json", ".jsonl", ".md", ".txt", ".csv"}):
                    z.write(path, path.relative_to(HERE.parents[1]))
    with ZipFile(sources) as z:
        if z.testzip() is not None:
            raise ValueError("Source ZIP check failed")
    print(sources, digest(sources))


if __name__ == "__main__":
    main()
