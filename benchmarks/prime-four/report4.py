"""Read the archives, reject incomplete runs and recompute the four-generation results."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from random import Random
from statistics import median
import sys

from kernel4 import HERE, COMPARISON, V1, PREV, WORK, DIGEST, kernel3, literal
from race4 import FULL, TARGET, schedule

sys.path.insert(0, str(COMPARISON))
from report import (check, matches, read, rows, parse, rate, series, paired, CPUS)
sys.path.pop(0)

DATA = HERE / "results"
NAMES = dict(astra4="Astra 4", astra3="Astra 3", clang3="Clang, Astra 3 design",
             clang4="Clang, initial C port", index4="Clang, wider index", size4="Clang, smallest")
GROUPS = {8: (FULL, 12), 1: (FULL[:3], 12), 16: (FULL[:2], 4)}
NEW = ("astra4", "clang4", "index4", "size4")


def check_recorded(s):
    original = screen_check(DATA)
    check(matches(DATA / "screen.json", s["recorded"]), "Different original qualification")
    for k in ("kernel", "compiler", "source", "common", "header", "driver", "selected"):
        check(s[k] == original[k], "Changed qualification field " + k)
    check(list(s["flags"]) == list(original["flags"]), "Different qualifiers")
    for key, build in s["flags"].items():
        # COFF object timestamps can change. The linked /Brepro C drivers must be identical.
        for field in ("flags", "code", "constants", "verification", "sha256"):
            check(build[field] == original["flags"][key][field], "Rebuilt control differs " + key)


def screen_check(folder=DATA):
    s = read(folder / "screen.json")
    check(s["kernel"] == DIGEST and matches(HERE / "matched4.c", s["source"])
          and matches(COMPARISON / "matched.c", s["common"])
          and matches(V1 / "race.c", s["driver"]), "Source changed")
    if "recorded" in s:
        check(folder.resolve() != DATA.resolve() and "runs" not in s and "rates" not in s,
              "A replay cannot supply its own qualifying times")
        check_recorded(s)
        return s
    check((s["cpu"], s["rounds"], s["milliseconds"], s["warmup_ms"]) == (6, 5, 500, 200),
          "Qualification timing")
    expected = []
    for r in range(5):
        order = list(s["flags"])
        Random(8700+r).shuffle(order)
        expected.extend((r+1, k) for k in order)
    check(len(s["flags"]) == 16 and expected == [(r["round"], r["name"]) for r in s["runs"]],
          "Qualification order or missing trials")
    check(all(r["seconds"] >= .5 and r["passes"] > 0 and r["thread_cycles"] > 0
              and r["primes"] == 78498 and r["fingerprint"] == "4cfcb92275dc82b5"
              for r in s["runs"]), "Qualification bitmap, count or timing")
    rates = {k: median(series(s["runs"], k)) for k in s["flags"]}
    check(s["rates"] == rates and max(rates, key=rates.get) == s["selected"], "Selection")
    check(all("Verified 9368 passes" in v["verification"] and v["code"] > 0 and v["constants"] > 0
              for v in s["flags"].values()), "Unverified compiler option")
    return s


def builds(folder, s):
    h = read(folder / "hand.json")
    m = read(folder / "manifest.json")
    x = read(folder / "controls.json")
    data, labels = literal()
    check(h["kernel"] == m["kernels"]["astra4"] == DIGEST and h["work"] == m["work"] == WORK
          and h["kernel_bytes"] == len(data) and h["code_bytes"] == labels["@wheel"]
          and h["adapter"] == m["adapter4"], "Hand kernel or adapter")
    check(matches(folder / "manifest.json", x["manifest"])
          and matches(folder / "screen.json", m["qualification"])
          and matches(folder / "hand.json", m["hand"]), "Build records disagree")
    check(m["kernels"]["astra3"] == kernel3.DIGEST and s["selected"] == m["selected"]
          and m["clang4"] == s["flags"][s["selected"]]
          and m["compiler"] == h["compiler"] == s["compiler"], "Old kernel or compiler control")
    for file in (V1 / "race.c", PREV / "limits.c", PREV / "edges.c"):
        check(matches(file, h["source"][file.name]), file.name)
    check(h["source"]["shared.h"] == s["header"], "Shared C functions")
    check(m["checked"]["object"] == m["clang4"]["object"], "Clang object")
    source = (HERE / "matched4.c").read_text(encoding="ascii")
    wide = source.replace("y[first + gap*c]", "y[first + (size_t)gap*c]")
    check(source != wide and sha256(wide.encode()).hexdigest() == x["index4"]["source"]
          and x["index4"]["flags"] == m["clang4"]["flags"], "Wider index change")
    smallest = min(s["flags"], key=lambda k: s["flags"][k]["code"])
    check(smallest == x["size4"]["name"] and all(x["size4"][k] == s["flags"][smallest][k]
          for k in ("object", "code", "constants", "flags")), "Size control")
    prev = rows(COMPARISON / "results/windows.jsonl")[0]["manifest"]
    for k in ("cpu", "platform", "commit", "race_rs", "rustc", "verified", "boundaries", "runner"):
        check(m[k] == prev[k], k)
    check(m["clang3"]["source"] == s["common"] and m["clang3"]["options"] == prev["matched"]["flags"],
          "Astra 3 Clang flags")
    if folder.resolve() == DATA.resolve():
        check(m["clang3"]["reused"] and m["clang3"]["object"] == prev["matched"]["object"]
              and m["sha256"]["astra3"] == prev["sha256"]["astra3"]
              and m["sha256"]["clang3"] == prev["sha256"]["matched"], "Original pair changed")
    for extra in ("index4", "size4"):
        m[extra] = x[extra]
        m["sha256"].update(x[extra]["sha256"])
    for entry in (h, m["checked"], x["index4"], x["size4"]):
        check(all(entry[k] == m[k] for k in ("verified", "canaries", "boundaries"))
              and all(m["sha256"][k] == v for k, v in entry["sha256"].items()), "Missing checks")
    check(len({m["sha256"][k] for k in FULL}) == len(FULL), "Same exe counted twice")
    return m


def valid(row, seconds, workers):
    r = parse(row)
    check(r["label"] == "Astra_w30" and r["attrs"] == "algorithm=wheel,faithful=yes,bits=1"
          and r["passes"] > 0 and seconds <= r["seconds"] <= r["wall_s"] + .01
          and r["workers"] == workers, "Wrong timer, worker count or label")
    expected = (f"limit=1000000, primes=78498, bitmap=33335 bytes, passes={r['passes']}, "
                f"time={r['seconds']:.6f}s, threads={workers}, validated=yes")
    # The Rust string rounds decimal halfway cases from nanoseconds. Permit 1 microsecond.
    prefix, suffix = expected.split("time=")[0], expected[expected.index(", threads="):]
    value = r["validation"]
    check(value.startswith(prefix + "time=") and value.endswith(suffix), "Validation failed")
    check(abs(float(value.split("time=")[1].split("s,")[0])-r["seconds"]) <= 1.01e-6,
          "Inconsistent validation time")
    return r


def race_check(folder, m):
    header, body = rows(folder / "windows.jsonl")
    check(header["manifest"] == m and header["cores"] == [[i, i+1] for i in CPUS]
          and (header["seconds"], header["warmup"], header["target"]) == (5, 1, TARGET),
          "Builds, topology or clock")
    check(list(header["orders"]) == list(map(str, GROUPS)), "Race groups")
    result, ix = {}, 0
    for n, (names, rounds) in GROUPS.items():
        orders = header["orders"][str(n)]
        check(orders == schedule(names, rounds), "Race order")
        for pos in range(len(names)):
            check(Counter(r[pos] for r in orders) == Counter({k: rounds//len(names) for k in names}),
                  "Unbalanced position")
        check(Counter((a, b) for r in orders for a, b in zip(r, r[1:])) ==
              Counter({k: rounds//len(names) for k in permutations(names, 2)}), "Neighbours")
        mask = CPUS if n == 8 else [6] if n == 1 else list(range(16))
        result[n] = []
        for rn, order in enumerate([orders[0]] + orders):
            for key in order:
                check(ix < len(body), "Missing score")
                r = body[ix]
                ix += 1
                check((r["name"], r["round"], r["cpus"]) == (key, rn, mask), "Round or CPU mask")
                r = valid(r, 5 if rn else 1, n)
                if rn:
                    result[n].append(r)
    check(ix == len(body), "Extra scores")
    return result


def limit_check(folder, name, expected_object):
    header, body = rows(folder / f"limits-{name}.jsonl")
    check(header["name"] == name and header["cpus"] == CPUS and header["through"] == 10_000_000
          and header["object"] == expected_object and matches(PREV / "limits.c", header["source"]),
          f"{name} exhaustive build")
    check(len(body) == 10, "Incomplete range")
    low = 5
    for n, item in enumerate(body, 1):
        end = n * 1_000_000
        check((item["first"], item["last"], item["verified"]) == (low, end, end-low+1)
              and item["wall_s"] > 0, "Interval coverage")
        runs = []
        for i, cpu in enumerate(CPUS):
            first = low+i
            count = (end-first)//8+1
            runs.append(dict(first=first, last=first+8*(count-1), count=count, cpu=cpu, step=8))
        check(item["runs"] == runs, "Missing flags or overlaps")
        low = end + 1


def pilots():
    data = read(DATA / "pilots.json")
    check(data["builds"]["sm"]["kernel"] == DIGEST and data["builds"]["sm"]["work_bytes"] == WORK,
          "Pilot was a different kernel")
    result = []
    for item in data["runs"]:
        check(item["mask"] == CPUS and item["name"] in data["builds"], "Pilot name or mask")
        result.append(valid(item, 5, 8))
    check(len(result) == 25 and next(r for r in result if r["passes"]-8 > TARGET)["passes"]
          == 3005761, "Missing pilot or changed crossing")
    return result


def values(data, key):
    return series(data, key, lambda r: r["passes"])


def row_stats(data, key, baseline="astra4"):
    nums = values(data, key)
    gains = paired(data, baseline, key) if key != baseline else [0]*len(nums)
    return dict(n=len(nums), middle=median(nums), low=min(nums), peak=max(nums),
                rate=median(series(data, key)), delta=median(gains), wins=sum(v > 0 for v in gains))


def fmt(x):
    return f"{x:,}" if x % 1 else f"{x:,.0f}"


def stats(folder=DATA, full=True):
    s = screen_check(folder)
    m = builds(folder, s)
    results = race_check(folder, m)
    if full:
        for k in NEW:
            expected = read(folder / "hand.json")["object"] if k == "astra4" else m[k]["object"]
            limit_check(folder, k, expected)
    return s, m, results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder", type=Path, default=DATA)
    args = ap.parse_args()
    _, _, results = stats(args.folder)
    if args.folder.resolve() == DATA.resolve():
        pilots()
    for n, (names, _) in GROUPS.items():
        print(n, "worker" if n == 1 else "workers")
        for k in names:
            s = row_stats(results[n], k)
            lead = "" if k == "astra4" else f", Astra 4 lead {s['delta']:+.2f}%"
            print(f"{k:<8} {fmt(s['middle']):>11} median, {s['peak']:>9,} best, "
                  f"{s['rate']:>8,.0f}/s{lead}")
    top = max((r for r in results[8] if r["name"] == "astra4"), key=lambda r: r["passes"])
    print(f"Round {top['round']}, {top['passes']:,} in {top['seconds']:.9f}s, "
          f"at least {top['passes']-8:,} inside five seconds")
    print(sum(x-8 > TARGET for x in values(results[8], "astra4")), "of 12 over target")


if __name__ == "__main__":
    main()
