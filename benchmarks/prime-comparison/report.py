"""Validate the saved Windows races and recompute every score without running a sieve."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"
ARCHIVE = HERE.parent
RUST = "cokieminer-sieve"
NAMES = {"astra3": "Astra 3", "matched": "Astra 3 in C, Clang", "small": "Astra 3 in C, size",
         "astra2": "Astra 2", "astra": "Astra 1", RUST: "CokieMiner, tuned Rust",
         "upstream": "msubra, tuned Clang"}
CPUS = list(range(0, 16, 2))
A3 = "astra3"


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def matches(path, digest):
    # The original Windows screen was hashed with CRLF before Git stored it with LF.
    # Reconstruct that byte sequence from a checkout without changing the recorded hash.
    data = path.read_bytes()
    lf = data.replace(b"\r\n", b"\n")
    if digest in (sha256(data).hexdigest(), sha256(lf).hexdigest()):
        return True
    return path.name == "screen.json" and sha256(lf.replace(b"\n", b"\r\n")).hexdigest() == digest


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    header, *body = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return header, body


def prior(folder, name="windows"):
    return rows(ARCHIVE / folder / "results" / (name + ".jsonl"))


def parse(r):
    label, n, secs, threads, attrs = r["result"].split(";")
    return dict(r, passes=int(n), seconds=float(secs), workers=int(threads), label=label, attrs=attrs)


def rate(row):
    return row["passes"] / row["seconds"]


def cycles(row):
    return row["thread_cycles"] / row["passes"]


def series(data, name, metric=rate):
    return [metric(r) for r in sorted(data, key=lambda r: r["round"]) if r["name"] == name]


def summary(data, key, metric=rate):
    values = series(data, key, metric)
    return min(values), median(values), max(values)


def paired(data, a, b, metric=rate):
    pairs = {}
    for r in data:
        if r["name"] in (a, b):
            pair = pairs.setdefault(r["round"], {})
            check(r["name"] not in pair, "Duplicate observation")
            pair[r["name"]] = metric(r)
    check(pairs and all(set(pair) == {a, b} for pair in pairs.values()), "Incomplete pair")
    return [100*(pair[a]/pair[b]-1) for _, pair in sorted(pairs.items())]


def screen_check(path):
    s = read(path)
    check(matches(HERE / "matched.c", s["source"]) and
          matches(ARCHIVE / "primes/race.c", s["driver"]), "Source hash")
    check((s["cpu"], s["rounds"], s["milliseconds"], s["warmup_ms"]) == (6, 5, 500, 200),
          "Qualification protocol")
    check(len(s["flags"]) == 12 and Counter((r["round"], r["name"]) for r in s["runs"])
          == Counter((i, key) for i in range(1, 6) for key in s["flags"]), "Qualification grid")
    check(all(r["fingerprint"] == "4cfcb92275dc82b5" and r["primes"] == 78498
              and r["passes"] > 0 and r["seconds"] >= .5 for r in s["runs"]), "Bad screen")
    rates = {k: median(series(s["runs"], k)) for k in s["flags"]}
    check(rates == s["rates"] and max(rates, key=rates.get) == s["selected"], "Selection mismatch")
    check(all("Verified 9368 passes" in x["verification"] and x["code"] > 0 and x["constants"] > 0
              for x in s["flags"].values()), "Missing compiler checks")
    return s


def race_check(folder, s):
    h, body = rows(folder / "windows.jsonl")
    m = h["manifest"]
    if folder.resolve() == (ARCHIVE.parent / "build/prime-comparison/windows").resolve():
        older = read(ARCHIVE.parent / "build/prime-next/windows/manifest.json")
        release = read(ARCHIVE.parent / "build/prime-record/windows/manifest.json")
    else:
        older = prior("prime-next")[0]["manifest"]
        release = prior("prime-record")[0]["manifest"]
    for k in ("commit", "cpu", "platform", "race_rs", "rustc", "verified", "runner", "boundaries"):
        check(m[k] == release[k], k)
    check(len(body) == 104, "Expected 96 scores plus 8 warm-ups")
    check((h["rounds"], h["warmup"], h["seconds"]) == (12, 1, 5) and
          h["cores"] == [[i, i+1] for i in CPUS], "Clock or topology")
    check(m["selected"] == s["selected"] and m["matched"] == s["flags"][s["selected"]]
          and matches(folder / "screen.json", m["qualification"]), "Wrong selected build")
    check(m["kernels"] == {**older["kernels"], **release["kernels"]} and
          m["kernels"][A3] == s["kernel"], "Kernel mismatch")
    for k in ("astra", "astra2", RUST, A3):
        check(m["sha256"][k] == (release if k == A3 else older)["sha256"][k], k)
    check(m["rustflags"] == older["rustflags"] and
          m["upstream"]["source"] == read(ARCHIVE / "primes/windows/run.json")["sha256"]
          and matches(ARCHIVE / "primes/upstream.c", m["upstream"]["adapter"]), "Other controls")
    check(m["checks"] == {k: m["verified"] for k in ("matched", "upstream")}, "Missing verifier")
    result = {}
    data = iter(body)
    for n, names in [(8, ["astra", "matched", "upstream", A3, RUST, "astra2"]),
                     (1, [A3, "matched"])]:
        chosen = []
        order = h["orders"][str(n)]
        for pos in range(len(names)):
            check(Counter(r[pos] for r in order) == Counter({k: 12//len(names) for k in names}),
                  "Unbalanced positions")
        adjacent = Counter(pair for r in order for pair in zip(r, r[1:]))
        check(adjacent == Counter({k: 12//len(names) for k in permutations(names, 2)}),
              "Unbalanced neighbours")
        for i, plan in enumerate([names] + order):
            check(sorted(plan) == sorted(names), "Round plan")
            for name in plan:
                row = parse(next(data))
                v = row["validation"]
                check(row["round"] == i and row["name"] == name and row["workers"] == n
                      and row["cpus"] == (CPUS if n == 8 else [6]), "Unexpected order or CPU")
                check(row["label"] == ("CokieMiner_rust_w30" if name == RUST else "Astra_w30")
                      and row["attrs"] == "algorithm=wheel,faithful=yes,bits=1", "Label")
                check((5 if i else 1) <= row["seconds"] <= row["wall_s"] + .01 and
                      row["passes"] > 0 and v.startswith("limit=1000000, primes=78498, ")
                      and f'passes={row["passes"]},' in v and v.endswith(f"threads={n}, validated=yes")
                      and f"bitmap={33334 if name == RUST else 33335} bytes" in v, "Invalid run")
                if i:
                    chosen.append(row)
        check(len(chosen) == 12*len(names), "Incomplete race")
        result[n] = chosen
    check(next(data, None) is None, "Extra trial")
    return result


def clock_check(folder, s):
    h, body = rows(folder / "cycles.jsonl")
    check(len(body) == 72, "Expected 72 scores from the independent C clock")
    check(matches(folder / "screen.json", h["qualified"]) and h["cpu"] == 8 and
          h["warmup_ms"] == 200, "C clock")
    check(h["matched"] == s["selected"] and h["small"] ==
          min(s["flags"], key=lambda k: s["flags"][k]["code"]), "Wrong controls")
    for key in ("matched", "small"):
        check(h["sha256"][key] == s["flags"][h[key]]["sha256"], "C binary")
    check(h["object"] == s["flags"][s["selected"]]["object"], "Wrong object")
    check(all("Verified 9368 passes" in text for text in h["checks"].values()), "C checks")
    data = iter(body)
    result = {}
    for limit, primes, sec, rounds in [(1000000, 78498, 5, 12), (100000, 9592, 1, 6),
                                       (10000000, 664579, 1, 6)]:
        group = []
        for i, plan in enumerate(list(permutations((A3, "matched", "small"))) * (rounds//6)):
            for key in plan:
                r = next(data)
                check(r["round"] == i+1 and r["name"] == key and r["limit"] == limit
                      and r["primes"] == primes and r["seconds"] >= sec
                      and r["passes"] > 0 and r["thread_cycles"] > 0, "Secondary measurement")
                group.append(r)
        check(len({r["fingerprint"] for r in group}) == 1, "Bitmap mismatch")
        result[limit] = group
    check(next(data, None) is None, "Extra secondary run")
    return result


def limit_check(folder, s):
    header, blocks = rows(folder / "limits.jsonl")
    check(header["object"] == s["flags"][s["selected"]]["object"] and header["cpus"] == CPUS
          and matches(ARCHIVE / "prime-next/limits.c", header["source"]), "Exhaustive check")
    lo = 5
    for block in blocks:
        hi = block["last"]
        check(block["first"] == lo <= hi and block["verified"] == hi-lo+1 and
              len(block["runs"]) == 8, "Missing limits")
        for i, run in enumerate(block["runs"]):
            seq = range(lo+i, hi+1, 8)
            check(run == dict(first=seq[0], last=seq[-1], step=8, count=len(seq), cpu=CPUS[i]),
                  "Missing progression")
        lo = hi+1
    check(lo == header["through"] + 1 == 10_000_001, "Incomplete coverage")


def formatted(folder):
    s = screen_check(folder / "screen.json")
    races = race_check(folder, s)
    clocks = clock_check(folder, s)
    limit_check(folder, s)
    out = ["# Astra 3 and the compiler", "",
           "Generated from the [qualifier](results/screen.json), [Windows races](results/windows.jsonl), "
           "[cycle checks](results/cycles.jsonl) and [exhaustive check](results/limits.jsonl). "
           "See the [full account](../../docs/astra-prime-sieve.md) and [procedure](README.md).", ""]
    for n, data in races.items():
        keys = sorted(set(r["name"] for r in data), key=lambda k: -median(series(data, k)))
        out += [f"## {n} worker" + ("s" if n > 1 else "") + " on the Rust clock", "",
                "All twelve five-second rounds. Changes use paired rates relative to each opponent. "
                "The range gives all individual changes. Counts are the timer's reported passes.", "",
                "| Build | Low | Median | High | Median/s | Astra 3 lead | Range | Astra 3 wins |",
                "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for k in keys:
            lo, mid, hi = summary(data, k, lambda r: r["passes"])
            line = f"| {NAMES[k]} | {lo:,} | {mid:,} | {hi:,} | {median(series(data,k)):,.1f} |"
            if k == A3:
                line += " - | - | - |"
            else:
                diffs = paired(data, A3, k)
                line += (f" {median(diffs):+.2f}% | {min(diffs):+.2f}% to {max(diffs):+.2f}% |"
                         f" {sum(x>0 for x in diffs)}/12 |")
            out.append(line)
        out += ["", "| Round | " + " | ".join(NAMES[k] for k in keys) + " | Paired lead vs matched C |",
                "|---:|" + "---:|" * (len(keys)+1)]
        for i, gain in enumerate(paired(data, A3, "matched")):
            counts = [series(data, k, lambda r: r["passes"])[i] for k in keys]
            out.append(f"| {i+1} | " + " | ".join(f"{x:,}" for x in counts) + f" | {gain:+.2f}% |")
        out.append("")
    out += ["## Independent C clock on CPU 8", "",
            "Twelve five-second rounds at one million. Six one-second rounds at each other limit. "
            "Each launch includes a separate 200 ms warm-up. Cycle change is relative to the named C build. "
            "Negative values mean Astra used fewer Windows thread cycles per pass.", "",
            "| Limit | Build | Median/s | Cycles/pass | Astra 3 lead | Cycle change | Astra 3 wins |",
            "|---:|---|---:|---:|---:|---:|---:|"]
    for limit, data in clocks.items():
        for k in (A3, "matched", "small"):
            line = (f"| {limit:,} | {NAMES[k]} | {median(series(data,k)):,.1f} |"
                    f" {median(series(data,k,cycles)):,.0f} |")
            if k == A3:
                line += " - | - | - |"
            else:
                d = paired(data, A3, k)
                line += (f" {median(d):+.2f}% | {median(paired(data,A3,k,cycles)):+.2f}% |"
                         f" {sum(x>0 for x in d)}/{len(d)} |")
            out.append(line)
    out += ["", "## Clang qualification", "",
            "Five half-second runs per setting on CPU 6, excluded from the races. All use "
            "\x60-std=c11 -march=native\x60 with warnings enabled. "
            "The first row qualified for speed. The smallest code qualified for the size check.", "",
            "| Additional options | Code B | Constants B | Median/s |", "|---|---:|---:|---:|"]
    for k in sorted(s["flags"], key=lambda k: -s["rates"][k]):
        info = s["flags"][k]
        out.append(f'| \x60{" ".join(info["flags"][5:])}\x60 | {info["code"]:,} | '
                   f'{info["constants"]:,} | {s["rates"][k]:,.1f} |')
    out += ["", "The selected C object passed the reference comparison and guard-byte checks at "
            "every integer limit from 5 through 10,000,000 inclusive. The exhaustive run was untimed "
            "for scoring purposes.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DATA)
    p.add_argument("--check", action="store_true", help="also compare against RESULTS.md")
    args = p.parse_args()
    result = formatted(args.folder)
    if args.check:
        check(result == (HERE / "RESULTS.md").read_text(encoding="utf-8"), "Stale RESULTS.md")
        print("Verified qualification, 96 Rust-timed and 72 C-timed scores, coverage and tables.")
    else:
        print(result, end="")
