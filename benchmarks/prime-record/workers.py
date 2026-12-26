"""Find how many workers keep Astra 3 busiest on the local machine."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
from statistics import median

from challenge import NEW, OUT, checked, race


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", type=Path, default=OUT/"sweep.jsonl")
    ap.add_argument("--single-cpu", type=int, default=6)
    args = ap.parse_args()
    info = checked()
    cores = race.physical_cores()
    cpus = [c for group in zip(*cores, strict=True) for c in group]
    if sorted(cpus) != race.get_cpus() or args.single_cpu not in cpus:
        raise ValueError("Check allowed CPU mask and single-worker CPU")
    masks = {n: [args.single_cpu] if n == 1 else sorted(cpus[:n]) for n in range(1, len(cpus)+1)}
    order = list(masks)
    random.Random(8700).shuffle(order)
    # Reverse the order in each second round to balance time drift.
    other = order[len(order)//2:] + order[:len(order)//2]
    schedule = [order, order, order[::-1], other, other[::-1]]
    args.file.parent.mkdir(exist_ok=True, parents=True)
    scores = {n: [] for n in order}
    with args.file.open("x", encoding="utf-8", newline="\n") as f:
        def save(obj):
            f.write(json.dumps(obj, separators=(",", ":"))+"\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), manifest=info, single_cpu=args.single_cpu,
                  cores=cores, schedule=schedule, seconds=2))
        for i, counts in enumerate(schedule):
            for n in counts:
                row = race.measure(NEW, masks[n], 2 if i else 1, OUT)
                save(dict(round=i, cpus=masks[n], **row))
                if i:
                    scores[n].append(race.rate(row))
            print(f"Completed round {i}", flush=True)
    for k in sorted(scores):
        print(f"{k:2} workers   {median(scores[k]):,.0f}/s")


if __name__ == "__main__":
    main()
