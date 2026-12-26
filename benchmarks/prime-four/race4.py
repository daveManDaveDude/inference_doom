"""Time the verified builds on native Windows with the upstream Rust clock."""
import argparse
from itertools import permutations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
PORTABLE = (HERE / "manifest.json").is_file()
if not PORTABLE:
    sys.path.insert(0, str(HERE.parent / "prime-open"))
import race
if not PORTABLE:
    sys.path.pop(0)

OUT = HERE if PORTABLE else HERE.parents[1] / "build/prime-four/windows"
FULL = ("astra4", "index4", "clang4", "astra3", "clang3", "size4")
TARGET = 3_000_000
for key in FULL:
    race.LABELS[key] = race.LABELS[race.ASTRA]


def schedule(programs, rounds):
    # Every complete six-round block balances positions and ordered neighbours.
    if len(programs) == 3:
        orders = list(permutations(programs))
        return [list(orders[i % len(orders)]) for i in range(rounds)]
    offsets = (0, 1, 5, 2, 4, 3) if len(programs) == 6 else range(len(programs))
    return [[programs[(i+j) % len(programs)] for j in offsets] for i in range(rounds)]


def check():
    raw = (OUT / "manifest.json").read_bytes()
    info = json.loads(raw)
    controls = json.loads((OUT / "controls.json").read_text())
    if controls["manifest"] != sha256(raw).hexdigest():
        raise ValueError("The controls belong to a different manifest")
    for name in ("index4", "size4"):
        info[name] = controls[name]
        info["sha256"].update(controls[name]["sha256"])
    for key in FULL:
        for name in (key, "verify-" + key):
            exe = OUT / (name + race.SUFFIX)
            if sha256(exe.read_bytes()).hexdigest() != info["sha256"][name]:
                raise ValueError(f"Check the executable {exe}")
        if sp.check_output([exe], text=True).strip().splitlines() != info["verified"]:
            raise ValueError(f"Failed verification for {key}")
    return info


def run(file, workers, rounds, solo):
    info = check()
    cores = race.physical_cores()
    ids = [cpu for group in zip(*cores) for cpu in group]
    if len(cores) != 8 or sorted(ids) != race.get_cpus() or 6 not in ids:
        raise ValueError("The recorded schedule needs eight physical cores and CPU 6")
    if len(set(workers)) != len(workers) or max(workers) > len(ids):
        raise ValueError("Check the requested worker counts")
    schedules = {}
    for n in workers:
        programs = FULL[:1] if solo else FULL if n == 8 else FULL[:3] if n == 1 else FULL[:2]
        schedules[n] = schedule(programs, rounds or (4 if n == 16 else 12))
    file.parent.mkdir(parents=True, exist_ok=True)
    print("Verified all six builds. Saving", file, flush=True)
    with file.open("x", encoding="utf-8", newline="\n") as f:
        def save(item):
            f.write(json.dumps(item, separators=(",", ":")) + "\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), manifest=info, cores=cores,
                  seconds=5, warmup=1, target=TARGET, orders=schedules))
        for n, orders in schedules.items():
            mask = [6] if n == 1 else sorted(ids[:n])
            counts = []
            print("Logical CPUs", mask, flush=True)
            for i, order in enumerate([orders[0]] + orders):
                results = {}
                for name in order:
                    row = race.measure(name, mask, 5 if i else 1, OUT)
                    save(dict(round=i, cpus=mask, **row))
                    results[name] = int(row["result"].split(";")[1])
                print(f"Round {i:2}", "  ".join(f"{k} {v:,}" for k, v in results.items()), flush=True)
                if i:
                    counts.append(results["astra4"])
            hits = sum(count-n > TARGET for count in counts)
            print(f"Astra 4 best {max(counts):,}, median {median(counts):,}, "
                  f"strictly over the target {hits}/{len(counts)} times.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, nargs="+", choices=(1, 8, 16), default=[8, 1, 16])
    ap.add_argument("--rounds", type=int, help="default 12 on one and eight cores, 4 with SMT")
    ap.add_argument("--solo", action="store_true", help="time only Astra 4")
    ap.add_argument("--file", type=Path)
    args = ap.parse_args()
    if args.rounds is not None and args.rounds < 1:
        ap.error("Use at least one round")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run(args.file or OUT / f"race-{stamp}.jsonl", args.workers, args.rounds, args.solo)
