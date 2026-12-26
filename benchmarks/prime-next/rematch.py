"""Race both Astra kernels using the original CokieMiner runner and CPU masks."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
PORTABLE = (HERE/"manifest.json").is_file()
if not PORTABLE:
    sys.path.insert(0, str(HERE.parent/"prime-open"))
import race
if not PORTABLE:
    sys.path.pop(0)

A, B, R = "astra", "astra2", race.RUST
race.LABELS[B] = race.LABELS[A]  # identical adapter source, versions distinguished by file and hash
NAMES = {A: "Original", B: "Astra 2", R: "Rust (tuned)"}
OUT = HERE if PORTABLE else HERE.parents[1]/"build/prime-next"/("windows" if race.WIN else "linux")
TWO = ((A, B), (B, A))
THREE = ((A, B, R), (R, B, A), (B, R, A), (A, R, B), (R, A, B), (B, A, R))


def checked():
    info = json.loads((OUT/"manifest.json").read_text())
    for name in (A, B, R, "verify", "verify2"):
        path = OUT/(name+race.SUFFIX)
        if sha256(path.read_bytes()).hexdigest() != info["sha256"][name]:
            raise ValueError(f"File differs from verified build: {path}")
    for verifier in ("verify", "verify2"):
        result = sp.check_output([OUT/(verifier+race.SUFFIX)], text=True)
        if result.strip().splitlines() != info["verified"]:
            raise ValueError(f"{verifier} did not reproduce the flag check")
    print("Both kernels verified. 78,498 primes through 1,000,000.", flush=True)
    return info


def configuration(cpu):
    cpus = race.get_cpus()
    cores = race.physical_cores()
    order = [c for group in zip(*cores) for c in group]
    if sorted(order) != cpus or cpu not in cpus:
        raise ValueError(f"Expected a uniform CPU topology and --single-cpu from {cpus}, got {cores}")
    return cores, order


def run(path, sizes, cpu, rounds, seconds, rust):
    manifest = checked()
    cores, order = configuration(cpu)
    sizes = sizes or list(dict.fromkeys([1, len(cores), len(order)]))
    if not all(1 <= size <= len(order) for size in sizes) or len(set(sizes)) != len(sizes):
        raise ValueError("Specify distinct worker counts within the available processor range")
    orders = THREE if rust else TWO
    path.parent.mkdir(exist_ok=True, parents=True)
    print("Complete sieves per second. Round 0 warms up each program.")
    print(f"Writing {path}", flush=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        def save(row):
            f.write(json.dumps(row, separators=(",", ":"))+"\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), cores=cores, single_cpu=cpu,
                  workers=sizes, seconds=seconds, rounds=rounds, orders=orders, manifest=manifest))
        for size in sizes:
            mask = [cpu] if size == 1 else sorted(order[:size])
            rows = []
            for i in range(rounds+1):
                schedule = orders[(i-1) % len(orders)]
                rates = {}
                for name in schedule:
                    row = race.measure(name, mask, seconds if i else 1, OUT)
                    save(dict(round=i, cpus=mask, **row))
                    rates[name] = race.rate(row)
                if i:
                    rows.append(rates)
                print(f"{size:2}T | {i:2} | " +
                      "    ".join(f"{NAMES[k]} {v:,.0f}" for k, v in rates.items()), flush=True)
            lift = median(row[B]/row[A]-1 for row in rows)
            new = median(row[B] for row in rows)
            wins = sum(row[B] > row[A] for row in rows)
            print(f"Astra 2 median {new:,.0f}/s, {lift:+.2%} vs original, {wins}/{rounds} wins.\n", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--single-cpu", type=int, default=6)
    p.add_argument("--workers", type=int, nargs="+")
    p.add_argument("--seconds", type=int, default=5)
    p.add_argument("--rounds", type=int, default=12)
    p.add_argument("--rust", action="store_true", help="include tuned CokieMiner")
    p.add_argument("--quick", action="store_true", help="use two rounds, six if including Rust")
    p.add_argument("--file", type=Path)
    args = p.parse_args()
    cycle = len(THREE if args.rust else TWO)
    rounds = cycle if args.quick else args.rounds
    if rounds <= 0 or rounds % cycle or args.seconds < 1:
        p.error(f"Use positive seconds and a positive multiple of {cycle} rounds for a balanced race")
    path = args.file or OUT/datetime.now().strftime("rematch-%Y%m%d-%H%M%S.jsonl")
    run(path, args.workers, args.single_cpu, rounds, args.seconds, args.rust)


if __name__ == "__main__":
    main()
