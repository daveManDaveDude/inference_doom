"""Validate and summarize the saved rematch and controlled stage swaps."""
import argparse
from collections import defaultdict
from hashlib import sha256
from itertools import permutations
import json
import math
from pathlib import Path
from statistics import median

from kernel import DIGEST, HERE, V1, read_hex, require

RESULTS = HERE/"results"
EARLIER = HERE.parent/"prime-open/results"
A, B, R = "astra", "astra2", "cokieminer-sieve"
ORIGINAL = sha256(read_hex(V1/"astra.hex")).hexdigest()


def read(path):
    header, *rows = map(json.loads, path.read_text().splitlines())
    return header, rows


def rate(row):
    _, n, secs, *_ = row["result"].split(";")
    return int(n)/float(secs)


def verify_row(row, cpus, seconds, limit=1_000_000):
    label, n, elapsed, threads, attrs = row["result"].split(";")
    name = row["name"]
    check = row["validation"]
    require(label == ("CokieMiner_rust_w30" if name == R else "Astra_w30"), row)
    require(attrs == "algorithm=wheel,faithful=yes,bits=1" and int(n) > 0, row)
    require(int(threads) == len(cpus) and cpus == row["cpus"], row)
    require(math.isfinite(row["wall_s"]) and seconds-1e-5 <= float(elapsed) <= row["wall_s"]+.01, row)
    size = limit//30 + (1 if name == R else 2)
    count = {100_000: 9592, 1_000_000: 78498, 10_000_000: 664579}[limit]
    begin = f"limit={limit}, primes={count}, bitmap={size} bytes, passes={n}, time="
    end = f"s, threads={threads}, validated=yes"
    require(check.startswith(begin) and check.endswith(end), row)
    require(abs(float(check[len(begin):-len(end)])-float(elapsed)) <= 1e-6, row)


def race(path):
    meta, rows = read(path)
    manifest = meta["manifest"]
    require(manifest["kernels"] == {A: ORIGINAL, B: DIGEST}, "Kernel digest")
    require((manifest["code_bytes"], manifest["kernel_bytes"]) == (1332, 1596), "Sizes")
    require(manifest["verified"][0] == "limit=1000000 count=78498 sum=37550402023 last=999983",
            "Validation output")
    orders = meta["orders"]
    participants = [A, B, R] if len(orders) == 6 else [A, B]
    require(sorted(map(tuple, orders)) == sorted(permutations(participants)), "Starting orders")
    rounds, sizes = meta["rounds"], meta["workers"]
    require(rounds > 0 and not rounds % len(orders) and len(set(sizes)) == len(sizes), "Balance")
    cpu_order = [c for group in zip(*meta["cores"]) for c in group]
    require(len(rows) == len(sizes)*(rounds+1)*len(participants), "Incomplete or extra runs")
    groups = {}
    it = iter(rows)
    for workers in sizes:
        mask = [meta["single_cpu"]] if workers == 1 else sorted(cpu_order[:workers])
        require(len(mask) == workers and set(mask) <= set(cpu_order), "Affinity")
        scores = []
        for i in range(rounds+1):
            values = {}
            for name in orders[(i-1) % len(orders)]:
                row = next(it)
                require(row["round"] == i and name == row["name"], "Round or starting order")
                verify_row(row, mask, meta["seconds"] if i else 1)
                values[name] = row
            if i:
                scores.append(values)
        groups[workers] = scores
    return meta, groups


def preserved(meta, system):
    earlier, _ = read(EARLIER/(system+"-tuned.jsonl"))
    old = earlier["manifest"]
    new = meta["manifest"]
    for key in ("commit", "race_rs", "rustc", "cpu"):
        require(new[key] == old[key], f"Different {key}")
    for name in (A, R):
        require(new["sha256"][name] == old["sha256"][name], f"Changed opponent {name}")
    require(old["tuning"]["rustflags"] == new["rustflags"], "Changed Rust flags")


def summary(group):
    results = {}
    current = [rate(row[B]) for row in group]
    for name in group[0]:
        scores = [rate(row[name]) for row in group]
        counts = [int(row[name]["result"].split(";")[1]) for row in group]
        ratios = [a/b-1 for a, b in zip(current, scores)]
        results[name] = dict(median=median(scores), worst=min(scores), best=max(scores),
                             count=median(counts), peak=max(counts),
                             lead=median(ratios), wins=sum(x > 0 for x in ratios))
    return results


def historical():
    result = defaultdict(list)
    for name in ("windows", "windows-tuned"):
        meta, rows = read(EARLIER/(name+".jsonl"))
        require(meta["seconds"] == 5 and meta["manifest"]["kernel"] == ORIGINAL, name)
        for workers in meta["workers"]:
            scores = [r for r in rows if r["round"] and len(r["cpus"]) == workers and r["name"] == A]
            require(len(scores) == meta["rounds"], name)
            result[workers].append((median(map(rate, scores)), max(map(rate, scores)),
                                    max(int(row["result"].split(";")[1]) for row in scores)))
    return {k: tuple(map(max, zip(*v))) for k, v in result.items()}


def other_limits(path):
    meta, rows = read(path)
    require(meta["manifest"]["kernels"] == {A: ORIGINAL, B: DIGEST}, "Different kernels")
    require(meta["manifest"]["sha256"] == read(RESULTS/"windows.jsonl")[0]["manifest"]["sha256"],
            "Size checks used different binaries")
    require(len(rows) == 20 and meta["rounds"] == 4 and meta["seconds"] == 1, "Size runs")
    samples = {}
    it = iter(rows)
    for n in (100_000, 10_000_000):
        groups = []
        for i in range(5):
            current = {}
            for name in ((A, B) if i % 2 else (B, A)):
                row = next(it)
                require((row["round"], row["limit"], row["name"]) == (i, n, name), row)
                verify_row(row, [meta["single_cpu"]], 1, n)
                current[name] = row
            if i:
                groups.append(current)
        samples[n] = summary(groups)
    return samples


def coverage(path):
    header, rows = read(path)
    cpus = header["cpus"]
    require(header["kernel"] == DIGEST and len(cpus) == len(set(cpus)) > 0, "Checker identity")
    require(header["through"] == 10_000_000, "Expected full range")
    start = 5
    for segment in rows:
        end, step = segment["last"], len(cpus)
        require(segment["first"] == start and start <= end and len(segment["runs"]) == step,
                "Missing segment")
        total = 0
        for i, item in enumerate(segment["runs"]):
            first = start+i
            count = (end-first)//step + 1
            require(item == dict(first=first, last=first+(count-1)*step, step=step,
                                 cpu=cpus[i], count=count), "Missing or overlapping checks")
            total += count
        require(segment["verified"] == total == end-start+1, "Segment totals")
        start = end + 1
    require(start == header["through"]+1, "Incomplete coverage")
    return start - 5


def sweep(path):
    header, rows = read(path)
    require(header["seconds"] == 2 and header["manifest"]["kernels"][B] == DIGEST, "Sweep identity")
    require(header["manifest"]["sha256"][B] == read(RESULTS/"windows.jsonl")[0]["manifest"]["sha256"][B],
            "Worker sweep used a different executable")
    cpus = [c for group in zip(*header["cores"]) for c in group]
    schedule = header["schedule"]
    require(len(schedule) == 5 and len(rows) == len(cpus)*5, "Worker sweep lengths")
    require(schedule[1] == schedule[2][::-1] and schedule[3] == schedule[4][::-1],
            "Worker order was not reversed")
    scores = defaultdict(list)
    it = iter(rows)
    for i, jobs in enumerate(schedule):
        require(sorted(jobs) == list(range(1, len(cpus)+1)), "Worker counts")
        for size in jobs:
            row = next(it)
            require(row["round"] == i and row["name"] == B, "Sweep order")
            mask = [header["single_cpu"]] if size == 1 else sorted(cpus[:size])
            verify_row(row, mask, 2 if i else 1)
            if i:
                scores[size].append(rate(row))
    return {n: median(scores[n]) for n in sorted(scores)}


def stages(path):
    meta, rows = read(path)
    man = meta["manifest"]
    require(man["kernels"] == [ORIGINAL, DIGEST] and man["split"] == 149, "Different split")
    require(meta["rounds"] == 12 and len(rows) == 48 and meta["seconds"] == 1, "Control lengths")
    names = ["original", "pairs", "lists", "both"]
    for i, name in enumerate(names):
        entry = man["binaries"][name]
        require((entry["dense"], entry["sparse"]) == (i & 1, 2+(i >> 1)), entry)
        require("9368 passes" in entry["verified"], entry)
    groups = []
    positions = defaultdict(int)
    fingerprints = defaultdict(set)
    for i in range(12):
        result = {}
        for slot, row in enumerate(rows[i*4:i*4+4]):
            require(row["round"] == i+1 and row["primes"] == 78498 and
                    math.isfinite(row["seconds"]) and row["seconds"] >= 1 and row["passes"] > 0, row)
            positions[row["name"], slot] += 1
            fingerprints[man["binaries"][row["name"]]["sparse"]].add(row["fingerprint"])
            result[row["name"]] = row["passes"]/row["seconds"]
        require(set(result) == set(names), "Missing combination")
        groups.append(result)
    require(all(positions[n, pos] == 3 for n in names for pos in range(4)), "Unbalanced controls")
    require(all(len(hashes) == 1 for hashes in fingerprints.values()), "Inconsistent output including padding")
    return groups


def display(path, saved=False):
    meta, groups = race(path)
    if saved:
        preserved(meta, path.stem)
        require(sorted(groups) == [1, 8, 16] and meta["rounds"] == 12 and meta["seconds"] == 5,
                "Different race format")
    print(path.name, "median per second, range, median passes, peak passes, Astra 2 paired lead and wins")
    for n in sorted(groups):
        results = summary(groups[n])
        for key in [B, A, R]:
            if key not in results:
                continue
            r = results[key]
            lead = f'{r["lead"]:+.2%}, {r["wins"]}/{len(groups[n])}' if key != B else ""
            print(f'{n:2} {key:17} {r["median"]:10,.1f} {r["worst"]:8,.0f}..{r["best"]:8,.0f}  '
                  f'{r["count"]:11,.1f} {r["peak"]:9,} {lead}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", type=Path, nargs="*")
    args = ap.parse_args()
    if args.files:
        for path in args.files:
            display(path)
        return
    print("Earlier Windows records, best series median, best rate and highest count", historical())
    print(f'Verified every flag for {coverage(RESULTS/"limits.jsonl"):,} consecutive limits')
    for system in ("windows", "linux"):
        display(RESULTS/(system+".jsonl"), saved=True)
    print("Windows worker sweep", {n: round(x) for n, x in sweep(RESULTS/"sweep.jsonl").items()})
    for limit, trial in other_limits(RESULTS/"sizes.jsonl").items():
        print(f'{limit:10,} original {trial[A]["median"]:,.1f} Astra 2 {trial[B]["median"]:,.1f}'
              f' change {trial[A]["lead"]:+.2%}')
    groups = stages(RESULTS/"stages.jsonl")
    for key in ("original", "pairs", "lists", "both"):
        speed = median(row[key] for row in groups)
        gain = median(row[key]/row["original"]-1 for row in groups)
        print(f"{key:10} {speed:,.1f} {gain:+.2%}")


if __name__ == "__main__":
    main()
