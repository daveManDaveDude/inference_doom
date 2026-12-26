"""One-worker cross-checks at the two other sizes from the original experiment."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from rematch import OUT, TWO, checked, race
from report import verify_row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--single-cpu", type=int, default=6)
    p.add_argument("--file", type=Path, default=OUT/"sizes.jsonl")
    args = p.parse_args()
    info = checked()
    cpus = [args.single_cpu]
    args.file.parent.mkdir(exist_ok=True, parents=True)
    with args.file.open("x", encoding="utf-8", newline="\n") as f:
        def save(obj):
            f.write(json.dumps(obj, separators=(",", ":"))+"\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), manifest=info,
                  single_cpu=args.single_cpu, rounds=4, seconds=1))
        for limit in (100_000, 10_000_000):
            for i in range(5):
                for name in TWO[(i-1) % len(TWO)]:
                    command = [OUT/(name+race.SUFFIX), "--threads", "1", "--seconds", "1",
                               "--limit", str(limit)]
                    result, validation, wall = race.launch(command, cpus)
                    row = dict(name=name, cpus=cpus, limit=limit, round=i, result=result,
                               validation=validation, wall_s=round(wall, 6))
                    verify_row(row, cpus, 1, limit)
                    save(row)
                    print(f"{limit:10,} {i} {name:7} {race.rate(row):10,.0f}/s", flush=True)


if __name__ == "__main__":
    main()
