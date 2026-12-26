"""Run the five-second Astra 2 vs Astra 3 challenge on this PC."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
PORTABLE = (HERE / "manifest.json").is_file()
if not PORTABLE:
    sys.path.insert(0, str(HERE.parent / "prime-open"))
import race
if not PORTABLE:
    sys.path.pop(0)

OUT = HERE if PORTABLE else HERE.parents[1] / "build/prime-record" / ("windows" if race.WIN else "linux")
OLD, NEW = "astra2", "astra3"
TARGET = 2_400_000
ORDERS = ((OLD, NEW), (NEW, OLD))
for name in (OLD, NEW):
    race.LABELS[name] = race.LABELS[race.ASTRA]


def numbers(row):
    _, passes, elapsed, workers, _ = row["result"].split(";")
    # The clock is read after every pass. Only a worker's last pass may run late.
    count = int(passes)
    return count, count - int(workers), count / float(elapsed)


def checked():
    manifest = json.loads((OUT / "manifest.json").read_text())
    for name in (OLD, NEW, "verify2", "verify3"):
        path = OUT / (name + race.SUFFIX)
        if sha256(path.read_bytes()).hexdigest() != manifest["sha256"][name]:
            raise ValueError(f"Executable differs from verified build at {path}")
    for name in ("verify3", "verify2"):
        lines = sp.check_output([OUT / (name + race.SUFFIX)], text=True).strip().splitlines()
        if lines != manifest["verified"]:
            raise ValueError(f"Failed independent verification in {name}")
    print("Both builds verified. 78,498 primes through 1,000,000.", flush=True)
    return manifest


def run(log, sizes, rounds, single, solo=False):
    manifest = checked()
    cores = race.physical_cores()
    order = [cpu for group in zip(*cores) for cpu in group]
    sizes = sizes or [len(cores)]
    if (sorted(order) != race.get_cpus() or (1 in sizes and single not in order)
            or any(n < 1 or n > len(order) for n in sizes) or len(set(sizes)) != len(sizes)):
        raise ValueError(f"Check the affinity and requested workers against {cores}")
    schedules = ((NEW,),) if solo else ORDERS
    log.parent.mkdir(exist_ok=True, parents=True)
    print(f"Target {TARGET:,} passes in five seconds. Round 0 is a one-second warm-up.")
    print(f"Saving {log}", flush=True)
    with log.open("x", encoding="utf-8", newline="\n") as file:
        def save(row):
            file.write(json.dumps(row, separators=(",", ":")) + "\n")
            file.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), manifest=manifest, cores=cores,
                  workers=sizes, single_cpu=single, seconds=5, rounds=rounds, orders=schedules,
                  warmup=1, target=TARGET))
        for size in sizes:
            mask = [single] if size == 1 else sorted(order[:size])
            rows = []
            print(f"\n{size} worker{'s' if size != 1 else ''} on CPUs {mask}", flush=True)
            for i in range(rounds + 1):
                row = {}
                for name in schedules[(i-1) % len(schedules)]:
                    result = race.measure(name, mask, 5 if i else 1, OUT)
                    save(dict(round=i, cpus=mask, **result))
                    row[name] = numbers(result)
                print(f"Round {i:2}  " + "    ".join(
                    f"Astra {k[-1]}  {n:9,} passes  {r:7,.0f}/s" for k, (n, _, r) in row.items()),
                    flush=True)
                if i:
                    rows.append(row)
            peak = max(row[NEW][0] for row in rows)
            rate = median(row[NEW][2] for row in rows)
            hits = sum(row[NEW][1] > TARGET for row in rows)
            print(f"Astra 3 peak {peak:,}. Median {rate:,.0f}/s. "
                  f"Strict five-second target beaten in {hits}/{rounds} runs.", flush=True)
            if not solo:
                gains = [row[NEW][2] / row[OLD][2] - 1 for row in rows]
                print(f"Median paired gain {median(gains):+.2%}. "
                      f"Astra 3 won {sum(x > 0 for x in gains)}/{rounds}.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, nargs="+", help="default is one per physical core")
    parser.add_argument("--single-cpu", type=int, default=6)
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument("--solo", action="store_true", help="time Astra 3 alone")
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("At least one round is required")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run(args.file or OUT / f"challenge-{stamp}.jsonl",
        args.workers, args.rounds, args.single_cpu, args.solo)


if __name__ == "__main__":
    main()
