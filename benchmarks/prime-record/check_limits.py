"""Verify every supported integer limit on the primary machine, in disjoint ranges."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess as sp
import sys
from time import perf_counter

from kernel3 import DIGEST, PREV, require
from prepare_record import OUT, WIN, binary, clang, compile_check, digest

sys.path.insert(0, str(PREV))
from rematch import race
sys.path.pop(0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--through", type=int, default=10_000_000, choices=(1_000_000, 10_000_000))
    ap.add_argument("--file", type=Path, default=OUT/"limits.jsonl")
    args = ap.parse_args()
    require(not args.file.exists(), "Choose a fresh log name")
    # Guard initial CPU support before invoking the raw kernel from C.
    sp.run([binary(OUT, "verify3")], check=True)
    exe = compile_check("limits", PREV / "limits.c")
    compiler = clang() if WIN else "gcc"
    cpus = [siblings[0] for siblings in race.physical_cores()]
    step = len(cpus)
    args.file.parent.mkdir(parents=True, exist_ok=True)
    with args.file.open("x", encoding="utf-8", newline="\n") as file, ThreadPoolExecutor(step) as pool:
        def save(obj):
            file.write(json.dumps(obj, separators=(",", ":"))+"\n")
            file.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), kernel=DIGEST,
                  checker=digest(exe), cpus=cpus, through=args.through,
                  compiler=sp.check_output([compiler, "--version"], text=True).splitlines()[0]))
        for end in range(1_000_000, args.through+1, 1_000_000):
            low = max(5, end-999_999)
            started = perf_counter()

            def check(index):
                first = low + index
                cpu = cpus[index]
                text = sp.check_output([exe, str(first), str(end), str(step), str(cpu)], text=True)
                row = list(map(int, text.strip().split(",")))
                count = (end-first)//step+1
                require(row == [first, first+(count-1)*step, step, cpu, count], row)
                return dict(first=first, last=row[1], step=step, cpu=cpu, count=count)

            runs = list(pool.map(check, range(step)))
            count = sum(r["count"] for r in runs)
            require(count == end-low+1, "Coverage mismatch")
            save(dict(first=low, last=end, verified=count, runs=runs,
                      wall_s=round(perf_counter()-started, 3)))
            print(f"Verified every flag and both canaries for limits {low:,} to {end:,}", flush=True)


if __name__ == "__main__":
    main()
