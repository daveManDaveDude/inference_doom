"""Check each binary, then measure separate processes in counterbalanced order."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
import random
import subprocess as sp

from build import OUT, digest

WINDOWS = os.name == "nt"
DIR = OUT/"windows" if WINDOWS else OUT
COUNTS = {100_000: 9592, 1_000_000: 78498, 10_000_000: 664579}
FIELDS = ("round", "position", "name", "limit", "passes", "seconds", "count",
          "fnv1a64", "thread_cycles")


def orders(names, rounds, rng):
    # In each block each method occupies each position once. Each ordered pair
    # occurs once as adjacent methods within a row.
    if len(names) != 4 or rounds % 4:
        raise ValueError("Need four methods and a multiple of four rounds")
    for _ in range(rounds // 4):
        a, b, c, d = rng.sample(names, 4)
        rows = [(a,b,d,c), (b,c,a,d), (c,d,b,a), (d,a,c,b)]
        rng.shuffle(rows)
        yield from rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=16)
    parser.add_argument("--ms", type=int, default=5000)
    parser.add_argument("--cpu", type=int, default=6)
    parser.add_argument("--seed", type=int, default=8700)
    parser.add_argument("--additional", action="store_true", help="also test 100k and 10M")
    args = parser.parse_args()
    if args.rounds < 4 or args.rounds % 4 or args.ms < 1:
        parser.error("rounds must be a positive multiple of four and ms positive")
    manifest = json.loads((DIR/"build.json").read_text())
    names = list(manifest["builds"])
    files = {name: DIR/(name + (".exe" if WINDOWS else "")) for name in names}
    manifest["settings"] = vars(args)
    manifest["started_utc"] = datetime.now(timezone.utc).isoformat()
    for name, path in files.items():
        entry = manifest["builds"][name]
        if digest(path) != entry["sha256"]:
            raise ValueError(f"Rebuild required for {name}")
        message = sp.check_output([path, "--test"], text=True, timeout=120).strip()
        entry["verification"] = message
        print(name, message, flush=True)
    rng = random.Random(args.seed)
    cases = [(1_000_000, args.rounds, args.ms)]
    if args.additional:
        cases.extend([(100_000, 4, 1000), (10_000_000, 4, 1000)])
    with (DIR/"samples.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        for n, rounds, ms in cases:
            fingerprint = None
            for i, order in enumerate(orders(names, rounds, rng), 1):
                summary = []
                for position, name in enumerate(order, 1):
                    row = sp.check_output([files[name], str(n), str(ms), str(args.cpu)],
                                          text=True, timeout=ms/1000 + 30).strip().split(",")
                    size, passes, seconds, primes, signature, cycles = row
                    if (int(size) != n or int(passes) < 1 or float(seconds) + 1e-9 < ms/1000 or
                            int(primes) != COUNTS[n] or (int(cycles) > 0) != WINDOWS):
                        raise ValueError((name, row))
                    if fingerprint is None:
                        fingerprint = signature
                    if signature != fingerprint:
                        raise ValueError(f"{name} disagrees on the full buffer at {n}")
                    writer.writerow([i, position, name, *row])
                    f.flush()
                    summary.append(f"{name} {int(passes)/float(seconds):,.0f}")
                print(f"{n:,} round {i}/{rounds}   " + "   ".join(summary), flush=True)
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (DIR/"run.json").write_text(json.dumps(manifest, indent=2) + "\n", newline="\n")


if __name__ == "__main__":
    main()
