"""Check every supported integer limit with the independent Eratosthenes oracle."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter

from build4 import (OUT, OBJ, MANIFEST, SCREEN, SOURCES, binary, checker, digest, lines, now,
                    race, require)


def exhaustive(name, through=10_000_000):
    file = OUT / f"limits-{name}.jsonl"
    info = json.loads(MANIFEST.read_text())
    if name == "astra4":
        obj = OBJ
        expected = info["object"]
    elif name in ("index4", "size4"):
        other = json.loads((OUT / "controls.json").read_text())[name]
        obj = OUT / (other.get("name", name) + ".obj")
        expected = other["object"]
    else:
        screen = json.loads(SCREEN.read_text())
        obj = OUT / (screen["selected"] + ".obj")
        expected = screen["flags"][screen["selected"]]["object"]
    require(digest(obj) == expected, name)
    require(lines(binary(OUT, "verify-" + name)) == info["verified"], "Rust verification")
    for path, value in info["source"].items():
        require(digest(SOURCES / path) == value, path)
    exe = checker("limits.c", "limits-" + name, obj)
    cpus = [siblings[0] for siblings in race.physical_cores()]
    step = len(cpus)
    with file.open("x", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(step) as pool:
        def save(row):
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()

        save(dict(start=now(), name=name, object=expected, checker=digest(exe), cpus=cpus,
                  through=through, source=digest(SOURCES / "limits.c")))
        for end in range(1_000_000, through + 1, 1_000_000):
            low = max(5, end - 999_999)
            start = perf_counter()

            def part(i):
                first, cpu = low + i, cpus[i]
                output, = lines(exe, str(first), str(end), str(step), str(cpu))
                row = list(map(int, output.split(",")))
                count = (end - first) // step + 1
                require(row == [first, first + (count - 1)*step, step, cpu, count], row)
                return dict(first=first, last=row[1], step=step, cpu=cpu, count=count)

            runs = list(pool.map(part, range(step)))
            count = sum(r["count"] for r in runs)
            require(count == end - low + 1, "Missing limits")
            save(dict(first=low, last=end, verified=count, runs=runs,
                      wall_s=round(perf_counter() - start, 3)))
            print(f"{name} passed every integer limit from {low:,} through {end:,}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("astra4", "clang4", "index4", "size4"))
    exhaustive(parser.parse_args().name)
