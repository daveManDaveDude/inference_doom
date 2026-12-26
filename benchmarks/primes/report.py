"""Recompute every table from the saved samples. Python standard library only."""
import argparse
import csv
from collections import Counter
import json
import random
from statistics import median

from bench import COUNTS, FIELDS, orders
from build import COMMIT, HERE, SHA256
from screen import DIGEST

NAMES = {"astra": "Astra bytes", "gcc": "Upstream GCC", "gcc256": "Upstream GCC, tuned flags",
         "clang": "Upstream Clang", "clang256": "Upstream Clang, 256-bit preference",
         "tuned": "Astra schedule in C"}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def screen(path):
    manifest = json.loads(path.read_text())
    require(manifest["commit"] == COMMIT and manifest["source_digest"] == DIGEST, path)
    rows = []
    for key, entry in manifest["entries"].items():
        require(entry["single"], key)
        for result in entry["single"]:
            name, passes, seconds, threads, tags, *_ = result.split(";")
            require(threads == "1" and "faithful=yes" in tags and float(seconds) >= 5, result)
            rows.append((int(passes)/float(seconds), key, name, int(passes), seconds))
    require(len(rows) == 26 and max(rows)[1] == "c2-wheel", "Unexpected qualifier results")
    return sorted(rows, reverse=True)


def verify(folder):
    manifest = json.loads((folder/"run.json").read_text())
    settings = manifest["settings"]
    builds = manifest["builds"]
    require(manifest["commit"] == COMMIT and manifest["sha256"] == SHA256, folder)
    require(all(b["verification"].startswith("Verified 9368 passes") for b in builds.values()),
            "Verification failure")
    require(builds["astra"]["code"] == manifest["labels"]["@wheel"], "Wrong code size")
    with (folder/"samples.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        require(tuple(reader.fieldnames) == FIELDS, "Wrong CSV columns")
        rows = list(reader)
    rng = random.Random(settings["seed"])
    cases = [(1_000_000, settings["rounds"], settings["ms"])]
    if settings["additional"]:
        cases += [(100_000, 4, 1000), (10_000_000, 4, 1000)]
    samples = {}
    windows = "clang" in builds
    for n, rounds, ms in cases:
        result = {name: [] for name in builds}
        expected = None
        positions = Counter()
        for rnd, order in enumerate(orders(list(builds), rounds, rng), 1):
            for j, name in enumerate(order, 1):
                require(rows, "Missing samples")
                row = rows.pop(0)
                require((int(row["round"]), int(row["position"]), row["name"], int(row["limit"]))
                        == (rnd, j, name, n), f"Unexpected order at {row}")
                positions[name, j] += 1
                duration, count = float(row["seconds"]), int(row["passes"])
                cycles = int(row["thread_cycles"])
                require(duration + 1e-9 >= ms/1000 and count > 0, row)
                require(cycles > 0 if windows else cycles == 0, row)
                require(int(row["count"]) == COUNTS[n], row)
                expected = expected or row["fnv1a64"]
                require(row["fnv1a64"] == expected, row)
                result[name].append((count, count/duration, cycles/count))
        require(set(positions.values()) == {rounds//4} and len(positions) == 16, positions)
        samples[n] = (result, expected)
    require(not rows, "Extra unmatched samples")
    return manifest, samples


def tables(folder):
    manifest, samples = verify(folder)
    builds = manifest["builds"]
    windows = "clang" in builds
    settings = manifest["settings"]
    compiler = manifest["compiler"].split(" (")[0] if windows else "GCC " + manifest["compiler"].split()[-1]
    out = [f'{manifest["cpu"]} · {manifest["host"]} · {compiler}',
           "", f'Logical CPU {settings["cpu"]}, {settings["rounds"]} rounds of '
               f'{settings["ms"]/1000:g} s at one million. Each build passed 9,368 checks.',
           "", "| Build | Code B | Constants B | Whole file B | Median passes | Passes/s | µs/pass |" +
           (" Thread cycles/pass |" if windows else ""),
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |" + (" ---: |" if windows else "")]
    main, signature = samples[1_000_000]
    for name, entry in builds.items():
        count, rate, cycles = map(median, zip(*main[name]))
        out.append(f'| {NAMES[name]} | {entry["code"]:,} | {entry["constants"]:,} | '
                   f'{entry["file"]:,} | {count:,.1f} | {rate:,.1f} | '
                   f'{median(1e6 / x[1] for x in main[name]):.3f} |' +
                   (f" {cycles:,.0f} |" if windows else ""))
    out += ["", f"All timed runs at one million returned 78,498 primes and buffer fingerprint "
            f"\x60{signature}\x60.", "", "### Astra relative to each control by round", "",
            "| Control | Median throughput change | Full range | Faster rounds | Median time change |" +
            (" Median thread cycle change |" if windows else ""),
            "| --- | ---: | ---: | ---: | ---: |" + (" ---: |" if windows else "")]
    for name in builds:
        if name == "astra":
            continue
        ratios = [a[1]/b[1] for a, b in zip(main["astra"], main[name])]
        pct = [100*(r-1) for r in ratios]
        changes = [100*(1/r-1) for r in ratios]
        timing = f"{median(changes):+.2f}%"
        line = (f"| {NAMES[name]} | {median(pct):+.2f}% | {min(pct):+.2f}% to {max(pct):+.2f}% | "
                f"{sum(r>1 for r in ratios)}/{len(ratios)} | {timing} |")
        if windows:
            delta = median(100*(a[2]/b[2]-1) for a, b in zip(main["astra"], main[name]))
            line += f" {delta:+.2f}% |"
        out.append(line)
    if settings["additional"]:
        out += ["", "### Other limits", "",
                "Median passes per second across four one-second rounds per limit.", "",
                "| Build | 100,000 | 10,000,000 |", "| --- | ---: | ---: |"]
        for name in builds:
            rates = [median(v[1] for v in samples[n][0][name]) for n in (100_000, 10_000_000)]
            out.append(f"| {NAMES[name]} | {rates[0]:,.1f} | {rates[1]:,.1f} |")
    return "\n".join(out)


def report():
    output = ["# Prime sieve measurements", "", "Generated from the raw runs by [report.py](report.py). "
              "The [benchmark guide](README.md) explains the builds and what each measurement includes."]
    signatures = {}
    for platform, title in (("linux", "GCC on Ubuntu under WSL2"), ("windows", "Clang on Windows")):
        folder = HERE/platform
        _, samples = verify(folder)
        for n, (_, signature) in samples.items():
            require(signatures.setdefault(n, signature) == signature, "Cross-platform mismatch")
        output += ["", f"## {title}", "", f"[Samples]({platform}/samples.csv) · "
                   f"[Flags, hashes and verification]({platform}/run.json)", "", tables(folder)]
    repeat = HERE/"repeat"
    if repeat.exists():
        original, _ = verify(HERE/"windows")
        rebuilt, observations = verify(repeat)
        require(original["builds"] == rebuilt["builds"], "Different Windows binaries")
        require(signatures[1_000_000] == observations[1_000_000][1], "Different Windows output")
        output += ["", "## Separate Windows repeat", "",
                   "A clean build from the pinned source produced identical executable hashes. "
                   "This repeat used a different order and processor. The two runs are reported separately.",
                   "", "[Samples](repeat/samples.csv) · [Build and order](repeat/run.json)",
                   "", tables(repeat)]
    rows = screen(HERE/"screen.json")
    output += ["", "## Qualifier", "",
               "One run per entry with its own timer, sorted by measured passes per second. "
               "See [screen.json](screen.json) for flags, source paths and program output.", "",
               "| Build | Upstream label | Passes | Seconds | Passes/s |",
               "| --- | --- | ---: | ---: | ---: |"]
    for rate, key, name, passes, seconds in rows:
        output.append(f"| {key} | \x60{name}\x60 | {passes:,} | {seconds} | {rate:,.1f} |")
    return "\n".join(output) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--local", action="store_true", help="print the most recent local run")
    group.add_argument("--write", action="store_true", help="refresh RESULTS.md from saved evidence")
    args = parser.parse_args()
    if args.local:
        from bench import DIR
        print(tables(DIR))
    elif args.write:
        (HERE/"RESULTS.md").write_text(report(), encoding="utf-8", newline="\n")
    else:
        require(report() == (HERE/"RESULTS.md").read_text(encoding="utf-8"), "Stale report")
        print("Verified samples, order, counts, fingerprints and published tables.")
