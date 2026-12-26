"""Validate the raw logs and summarize paired throughput with no outlier removal."""
import argparse
import json
from pathlib import Path
from statistics import median

from prepare import COMMIT, HERE, KERNEL, ROOT
from race import ASTRA, C, RUST, LABELS, rate


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def read_log(path):
    meta, *rows = map(json.loads, path.read_text().splitlines())
    manifest = meta["manifest"]
    require(manifest["commit"] == COMMIT and manifest["kernel"] == KERNEL, "source changed")
    require(manifest["verified"][0] == "limit=1000000 count=78498 sum=37550402023 last=999983",
            "missing verification")
    names = set(manifest["sha256"]) - {"verify"}
    require(names in ({RUST, ASTRA}, {RUST, ASTRA, C}), "unexpected entrants")
    groups = {}
    masks = {}
    for r in rows:
        workers, n, name = len(r["cpus"]), r["round"], r["name"]
        require(name in names and workers in meta["workers"] and 0 <= n <= meta["rounds"],
                "unknown entry, worker count or round")
        if workers not in masks:
            masks[workers] = r["cpus"]
        require(r["cpus"] == masks[workers] and len(set(r["cpus"])) == workers, "affinity mismatch")
        label, passes, duration, threads, tags = r["result"].split(";")
        require(label == LABELS[name] and int(threads) == workers and int(passes) > 0, "result fields")
        require(tags == "algorithm=wheel,faithful=yes,bits=1", "entry tags")
        seconds = meta["seconds"] if n else 1
        require(seconds - 0.00001 <= float(duration) <= r["wall_s"] + 0.01, "clock disagreement")
        check = r["validation"]
        if name == C:
            require("Limit: 1000000, Counts: 78498/78498, Valid: Pass" in check, "invalid C result")
        else:
            require(f"passes={passes}," in check and f"threads={threads}, validated=yes" in check
                    and check.startswith("limit=1000000, primes=78498,"), "invalid result")
        target = groups.setdefault((workers, n), {})
        require(name not in target, "duplicate result")
        target[name] = rate(r)
    require(len(groups) == (meta["rounds"] + 1) * len(meta["workers"]), "extra or missing rounds")
    for workers in meta["workers"]:
        for n in range(meta["rounds"]+1):
            require(set(groups.get((workers, n), {})) == names, "missing entry")
        for name in names:
            positions = [list(groups[workers, n]).index(name) for n in range(1, meta["rounds"]+1)]
            counts = [positions.count(i) for i in range(len(names))]
            require(max(counts) - min(counts) <= 1, "unbalanced order")
    return meta, groups


def summarize(path):
    meta, groups = read_log(path)
    result = []
    for workers in meta["workers"]:
        rows = [groups[workers, i] for i in range(1, meta["rounds"]+1)]
        medians = {s: median(row[s] for row in rows) for s in rows[0]}
        ratios = {}
        for name in (RUST, C):
            if name in medians:
                series = [row[ASTRA]/row[name] for row in rows]
                ratios[name] = dict(median=median(series), low=min(series), high=max(series),
                                    wins=sum(r > 1 for r in series))
        result.append(dict(workers=workers, median=medians, ratio=ratios,
                           rounds=len(rows), seconds=meta["seconds"]))
    return result


def table(logs):
    lines = [
        "| System | Workers | Astra/s | Rust/s | C/s | Lead over Rust | Wins | Lead over C | Wins |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for platform, path in logs:
        for row in summarize(path):
            m = row["median"]
            def pair(name):
                if name not in m:
                    return "- | -"
                v = row["ratio"][name]
                return f"{v['median']-1:+.2%} | {v['wins']}/{row['rounds']}"
            c_rate = f"{m[C]:,.0f}" if C in m else "-"
            lines.append(f"| {platform} | {row['workers']} | {m[ASTRA]:,.0f} | {m[RUST]:,.0f} | "
                         f"{c_rate} | {pair(RUST)} | {pair(C)} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, help="default: saved Windows and Linux results")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--local", action="store_true", help="check both fresh runs under build/")
    args = parser.parse_args()
    logs = [(p.stem, p) for p in args.files]
    if not logs:
        logs = [(title, ROOT/key/"runs.jsonl" if args.local else HERE/"results"/(key+".jsonl"))
                for title, key in (("Windows", "windows"), ("WSL2", "linux"))]
    if args.json:
        print(json.dumps({k: summarize(v) for k, v in logs}, indent=2))
    else:
        print(table(logs))


if __name__ == "__main__":
    main()
