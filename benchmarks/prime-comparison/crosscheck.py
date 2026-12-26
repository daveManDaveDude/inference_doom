"""Second clock, a different core and two other limits. Then check every limit."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from itertools import permutations
import json
import subprocess as sp
from time import perf_counter

from qualify import (OUT, PREV, RELEASE, V1, binary, c_rate, compile_c, digest, literal,
                     require, test)
from prepare_record import OBJ
from challenge import race

SCHEDULE = list(permutations(("astra3", "matched", "small")))
CASES = [(1_000_000, 78_498, 5000, 12), (100_000, 9_592, 1000, 6),
         (10_000_000, 664_579, 1000, 6)]


def save(f, row):
    f.write(json.dumps(row, separators=(",", ":")) + "\n")
    f.flush()


def start():
    return datetime.now(timezone.utc).isoformat()


def clock(screen, obj):
    log = OUT / "cycles.jsonl"
    require(digest(OUT / "race.obj") == screen["driver_object"] and
            digest(V1 / "race.c") == screen["driver"], "Driver changed")
    speed = screen["selected"]
    size = min(screen["flags"], key=lambda k: screen["flags"][k]["code"])
    programs = {"astra3": binary(OUT, "a3-c-clock"), "matched": binary(OUT, speed),
                "small": binary(OUT, size)}
    compile_c("-fuse-ld=lld", "race.obj", OBJ, "-Xlinker", "/Brepro", "-o", programs["astra3"])
    require(programs["astra3"].read_bytes().count(literal()[0]) == 1, "Astra 3 bytes")
    for name, key in [("matched", speed), ("small", size)]:
        require(digest(programs[name]) == screen["flags"][key]["sha256"], key)
    checks = {name: test(exe) for name, exe in programs.items()}
    cpu = 8
    with log.open("x", encoding="utf-8", newline="\n") as f:
        save(f, dict(start=start(), cpu=cpu, sha256={k: digest(p) for k, p in programs.items()},
                     qualified=digest(OUT / "screen.json"), matched=speed, small=size,
                     object=digest(obj), checks=checks, cases=CASES, order=SCHEDULE, warmup_ms=200))
        for limit, count, ms, rounds in CASES:
            fingerprints = set()
            for r in range(rounds):
                scores = {}
                for name in SCHEDULE[r % len(SCHEDULE)]:
                    text = sp.check_output([programs[name], str(limit), str(ms), str(cpu)], text=True)
                    n, passes, sec, primes, h, cycles = text.strip().split(",")
                    row = dict(name=name, round=r+1, limit=int(n), passes=int(passes), seconds=float(sec),
                               primes=int(primes), fingerprint=h, thread_cycles=int(cycles))
                    require(row["limit"] == limit and row["primes"] == count and row["passes"] > 0
                            and row["seconds"] >= ms/1000 and row["thread_cycles"] > 0, row)
                    save(f, row)
                    fingerprints.add(h)
                    scores[name] = round(c_rate(row))
                require(len(fingerprints) == 1, "Check all bitmap bytes")
                print(limit, r+1, scores, flush=True)


def exhaustive(obj):
    """All integer limits 5..10,000,000. Workers cover disjoint progressions."""
    log = OUT / "limits.jsonl"
    exe = binary(OUT, "limits")
    compile_c("-fuse-ld=lld", "-O3", "-std=c11", "-mxsave", "-I", V1, PREV / "limits.c",
              obj, "-o", exe)
    cpus = [core[0] for core in race.physical_cores()]
    step = len(cpus)
    with log.open("x", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(step) as pool:
        save(f, dict(start=start(), object=digest(obj), checker=digest(exe), cpus=cpus,
                     through=10_000_000, source=digest(PREV / "limits.c")))
        for end in range(1_000_000, 10_000_001, 1_000_000):
            low = max(5, end-999_999)
            t = perf_counter()

            def check(i):
                first, cpu = low+i, cpus[i]
                args = [exe, str(first), str(end), str(step), str(cpu)]
                actual = list(map(int, sp.check_output(args, text=True).strip().split(",")))
                count = (end-first)//step + 1
                last = first+(count-1)*step
                require(actual == [first, last, step, cpu, count], actual)
                return dict(first=first, last=last, step=step, cpu=cpu, count=count)

            runs = list(pool.map(check, range(step)))
            require(sum(x["count"] for x in runs) == end-low+1, "Coverage")
            save(f, dict(first=low, last=end, verified=end-low+1, runs=runs,
                         wall_s=round(perf_counter()-t, 3)))
            print("Verified through", end, flush=True)


def main():
    screen = json.loads((OUT / "screen.json").read_text())
    obj = OUT / (screen["selected"] + ".obj")
    require(digest(obj) == screen["flags"][screen["selected"]]["object"], "Control changed")
    release = json.loads((RELEASE / "manifest.json").read_text())
    verify = binary(RELEASE, "verify3")
    require(digest(verify) == release["sha256"]["verify3"], "Astra build changed")
    sp.run([verify], check=True)
    clock(screen, obj)
    exhaustive(obj)


if __name__ == "__main__":
    main()
