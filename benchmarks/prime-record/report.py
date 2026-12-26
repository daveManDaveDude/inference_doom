"""Check each log, processor mask and trial before summarising five-second results."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from challenge import NEW, OLD, ORDERS, TARGET, numbers
from kernel3 import DIGEST, HERE, PREV, literal, previous, require

RESULTS = HERE / "results"


def load(path):
    head, *rows = [json.loads(line) for line in path.read_text().splitlines()]
    return head, rows


def coverage():
    meta, chunks = load(RESULTS / "limits.jsonl")
    require(meta["kernel"] == DIGEST and meta["through"] == 10_000_000, "Verification target")
    low = 5
    cpus = meta["cpus"]
    step = len(cpus)
    require(step and len(set(cpus)) == step, "CPU list")
    for chunk in chunks:
        high = chunk["last"]
        require(chunk["first"] == low and chunk["verified"] == high - low + 1, "Coverage")
        for j, (cpu, run) in enumerate(zip(cpus, chunk["runs"], strict=True)):
            first = low + j
            count = (high - first) // step + 1
            require(run == dict(first=first, last=first + (count-1)*step,
                                step=step, cpu=cpu, count=count), run)
        low = high + 1
    require(low == meta["through"] + 1, "Missing limits")
    print(f"Exhaustive verification covered {low-5:,} limits.")


def series(path):
    meta, rows = load(path)
    archive, oldrows = load(PREV / "results/windows.jsonl")
    prior, current = archive["manifest"], meta["manifest"]
    require(current["kernels"] == {OLD: previous.DIGEST, NEW: DIGEST}, "Kernel mismatch")
    require(current["race_rs"] == prior["race_rs"], "Timer mismatch")
    require(meta["target"] == TARGET and meta["seconds"] == 5 and meta["warmup"] == 1, "Clock")
    if path.name == "windows.jsonl":
        require(all(current[k] == prior[k] for k in ("cpu", "rustc", "commit", "verified")),
                "Comparison platform mismatch")
        require(current["sha256"][OLD] == prior["sha256"][OLD], "Baseline executable mismatch")
        require(meta["rounds"] == 12 and meta["workers"] == [8], "Scored configuration")
    history = max(numbers(r)[0] for r in oldrows if r["round"] and r["name"] == OLD)
    print(path.name, current["cpu"], current["platform"])
    print(f"Prior Astra 2 best {history:,}")
    orders = tuple(tuple(x) for x in meta["orders"])
    require(orders in (ORDERS, ((NEW,),)), "Order")
    count = meta["rounds"]
    cpus = [c for group in zip(*meta["cores"], strict=True) for c in group]
    require(len(set(cpus)) == len(cpus), "Topology")
    trials = iter(rows)
    for size in meta["workers"]:
        mask = [meta["single_cpu"]] if size == 1 else sorted(cpus[:size])
        scored = []
        for i in range(count + 1):
            pair = {}
            for name in orders[(i-1) % len(orders)]:
                r = next(trials)
                require((r["round"], r["name"], r["cpus"]) == (i, name, mask), r)
                label, n, elapsed, workers, attrs = r["result"].split(";")
                require(label == "Astra_w30" and attrs == "algorithm=wheel,faithful=yes,bits=1", r)
                require(int(workers) == size and int(n) > 0 and
                        (5 if i else 1) <= float(elapsed) <= r["wall_s"] + 0.01, r)
                require(r["validation"] ==
                        f"limit=1000000, primes=78498, bitmap=33335 bytes, passes={n}, "
                        f"time={float(elapsed):.6f}s, threads={size}, validated=yes", r)
                pair[name] = numbers(r)
            if i:
                scored.append(pair)
        print(f"{size} workers, {count} rounds, CPUs {mask}")
        for name in orders[0]:
            raw, strict, rates = zip(*(s[name] for s in scored))
            peak = raw.index(max(raw)) + 1
            print(f"{name}   low {min(raw):,}   median {median(raw):,.1f}   best {max(raw):,} "
                  f"(round {peak})   median {median(rates):,.2f}/s   best {max(rates):,.2f}/s")
            print(f"  At least {min(strict):,} to {max(strict):,} before the deadline. "
                  f"Strict wins over {TARGET:,} in {sum(v > TARGET for v in strict)}/{count}.")
            if name == NEW and size == 8:
                print(f"  Best vs archive {max(raw) - history:+,} ({max(raw)/history-1:+.2%})")
                print(f"  Over 2.5M in {sum(v > 2_500_000 for v in strict)}, "
                      f"over 2.6M in {sum(v > 2_600_000 for v in strict)}.")
        if OLD in orders[0]:
            lifts = [s[NEW][2] / s[OLD][2] - 1 for s in scored]
            print(f"  Paired median {median(lifts):+.2%}, range {min(lifts):+.2%} to "
                  f"{max(lifts):+.2%}, wins {sum(g > 0 for g in lifts)}/{count}")
    require(next(trials, None) is None, "Extra trials")


def pilot():
    info, rows = load(RESULTS / "pilot.jsonl")
    require(info["kernel"] == DIGEST and [r["name"] for r in rows] ==
            ["queue3a", OLD, "queue3a"], "Development runs")
    for r in rows:
        require(r["mask"] == list(range(0, 16, 2)) and
                "limit=1000000, primes=78498," in r["validation"] and
                r["validation"].endswith("validated=yes") and
                5 <= float(r["result"].split(";")[2]) <= r["wall_s"], r)
    print("Development runs, excluded from scoring", [numbers(r)[0] for r in rows])


def sweep():
    meta, trials = load(RESULTS / "sweep.jsonl")
    require(meta["manifest"]["kernels"][NEW] == DIGEST and meta["seconds"] == 2, "Sweep")
    order = [cpu for group in zip(*meta["cores"], strict=True) for cpu in group]
    rates = {i: [] for i in range(1, len(order) + 1)}
    schedule = meta["schedule"]
    require(len(schedule) == 5 and len(trials) == 5*len(order), "Trial count")
    rows = iter(trials)
    for i, counts in enumerate(schedule):
        require(sorted(counts) == sorted(rates), "Incomplete worker sweep")
        for n in counts:
            r = next(rows)
            mask = [meta["single_cpu"]] if n == 1 else sorted(order[:n])
            _, _, elapsed, workers, _ = r["result"].split(";")
            require(r["round"] == i and r["cpus"] == mask and int(workers) == n and
                    r["name"] == NEW and "primes=78498," in r["validation"] and
                    r["validation"].endswith("validated=yes") and
                    (2 if i else 1) <= float(elapsed) <= r["wall_s"] + 0.01, r)
            if i:
                rates[n].append(numbers(r)[2])
    print("Worker sweep   " + "   ".join(f"{n}T {median(v):,.0f}/s" for n, v in rates.items()))


def controls():
    from controls import NAMES, ORDERS as DESIGN, variants
    info, data = load(RESULTS / "controls.jsonl")
    for name, body in zip(NAMES, variants(), strict=True):
        require(info["manifest"][name]["kernel"] == sha256(body).hexdigest(), name)
    require(len(data) == 32 and info["rounds"] == 8 and info["seconds"] == 1, "Control design")
    require(len({r["fingerprint"] for r in data}) == 1, "Different control bitmaps")
    rows = []
    for i, order in enumerate(DESIGN * 2):
        row = {}
        for j, index in enumerate(order):
            trial = data[4*i+j]
            require(trial["round"] == i+1 and trial["name"] == NAMES[index] and
                    trial["seconds"] >= 1 and trial["primes"] == 78_498, trial)
            row[index] = trial["passes"]/trial["seconds"]
        rows.append(row)
    print("Single-worker controls")
    for i, name in enumerate(NAMES):
        print(f"  {name} {median(r[i] for r in rows):,.1f}/s")
    for a, b in ((0, 1), (0, 2), (1, 3), (2, 3), (0, 3)):
        lift = median(r[b]/r[a]-1 for r in rows)
        print(f"  {NAMES[a]} to {NAMES[b]} {lift:+.2%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="*")
    args = parser.parse_args()
    literal()
    coverage()
    for path in args.logs or [RESULTS / "windows.jsonl", RESULTS / "workers.jsonl"]:
        series(path)
    if not args.logs:
        pilot()
        sweep()
        controls()
