"""Verify every supported integer limit on the primary machine, in disjoint ranges."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess as sp
from time import perf_counter

from kernel import DIGEST, HERE, V1, literal, require
from prepare_next import OUT, WIN, binary, clang, digest, package
from rematch import race


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--through", type=int, default=10_000_000, choices=(1_000_000, 10_000_000))
    ap.add_argument("--file", type=Path, default=OUT/"limits.jsonl")
    args = ap.parse_args()
    require(not args.file.exists(), "Choose a fresh log name")
    exe = binary(OUT, "limits")
    raw = literal()[0]
    obj = package(raw)
    # Execute the guarded feature check before any call to the bare kernel.
    sp.run([binary(OUT, "verify2")], check=True)
    cc = [clang(), "-fuse-ld=lld", "-mxsave"] if WIN else ["gcc", "-D_GNU_SOURCE", "-Wl,-z,noexecstack"]
    sp.run([*cc, "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-I", V1,
            HERE/"limits.c", obj, "-o", exe], check=True)
    require(exe.read_bytes().count(raw) == 1, "Different linked kernel")
    cpus = [siblings[0] for siblings in race.physical_cores()]
    step = len(cpus)
    args.file.parent.mkdir(parents=True, exist_ok=True)
    with args.file.open("x", encoding="utf-8", newline="\n") as file, ThreadPoolExecutor(step) as pool:
        def save(obj):
            file.write(json.dumps(obj, separators=(",", ":"))+"\n")
            file.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), kernel=DIGEST,
                  checker=digest(exe), cpus=cpus, through=args.through,
                  compiler=sp.check_output([cc[0], "--version"], text=True).splitlines()[0]))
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
