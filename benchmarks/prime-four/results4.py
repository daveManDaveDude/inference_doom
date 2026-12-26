"""Regenerate or check the score tables, including the independent C clock."""
import argparse
from hashlib import sha256
from statistics import median

from diagnostics4 import NAMES as TESTS, controls
from report4 import (DATA, HERE, FULL, NEW, NAMES, TARGET, GROUPS, rows, read, check, paired,
                     series, values, stats, schedule, row_stats, fmt, pilots)

LABEL = {**NAMES, "singles": "One factor at a time", "multiply": "Two multiplies per pair",
         "masked": "One masked output loop"}


def cycles(row):
    return row["thread_cycles"]/row["passes"]


def diagnostics(folder, m):
    header, body = rows(folder / "diagnostics.jsonl")
    check((header["cpu"], header["warmup_ms"], header["milliseconds"], header["limit"])
          == (8, 200, 1000, 1_000_000), "C clock settings")
    check(header["orders"] == schedule(TESTS, 12), "Control schedule")
    expected = [(i, k) for i, order in enumerate(header["orders"], 1) for k in order]
    check([(r["round"], r["name"]) for r in body] == expected, "Missing control or wrong order")
    programs = header["programs"]
    check(set(programs) == set(TESTS), "Missing controls")
    for name, data in controls().items():
        check(sha256(data).hexdigest() == programs[name]["kernel"], name)
    for key in ("astra4", "clang4", "index4"):
        check(programs[key]["sha256"] == m["sha256"][key+"-clock"], key)
    check(all(v["verification"] == m["canaries"][0] for v in programs.values()), "Control checks")
    check(all(r["primes"] == 78498 and r["fingerprint"] == "4cfcb92275dc82b5"
              and r["seconds"] >= 1 and r["thread_cycles"] > 0 and r["passes"] > 0 for r in body),
          "Control output or clock")
    return body


def summary(rows_, keys):
    output = ["| Build | Median passes | Peak passes | Median passes/s | Astra 4 lead | Astra wins |",
              "|---|---:|---:|---:|---:|---:|"]
    for k in keys:
        s = row_stats(rows_, k)
        outcome = f"{s['delta']:+.2f}% | {s['wins']}/{s['n']}" if k != "astra4" else "— | —"
        output.append(f"| {NAMES[k]} | {fmt(s['middle'])} | {s['peak']:,} | {s['rate']:,.0f} | {outcome} |")
    return "\n".join(output)


def rounds(runs, keys):
    nums = {k: values(runs, k) for k in keys}
    output = ["| Round | " + " | ".join(NAMES[k] for k in keys) + " |",
              "|---:|" + "---:|" * len(keys)]
    for i in range(len(nums[keys[0]])):
        cells = [f"{nums[k][i]:,}" for k in keys]
        if nums["astra4"][i] - 8 > TARGET:
            cells[0] = f"**{cells[0]}**"
        output.append(f"| {i+1} | " + " | ".join(cells) + " |")
    return "\n".join(output)


def render(folder=DATA):
    s, m, races = stats(folder)
    ctr = diagnostics(folder, m)
    e = races[8]
    peak = max((r for r in e if r["name"] == "astra4"), key=lambda r: r["passes"])
    hits = sum(x-8 > TARGET for x in values(e, "astra4"))
    best = peak["passes"]
    cast = paired(e, "index4", "clang4")
    scores = ["# The three million challenge",
              "[Illustrated report](../../output/pdf/astra-prime-sieve.pdf) · "
              "[Article](../../docs/astra-prime-sieve.md) · [Build and run](README.md) · "
              "[Raw race log](results/windows.jsonl)",
              f"**Astra 4 completed {best:,} fresh sieves in {peak['seconds']:.7f} seconds in round "
              f"{peak['round']}.** Each worker checks the shared deadline after each pass. Subtracting "
              f"all eight workers’ last passes leaves at least **{best-8:,} inside five seconds**. "
              f"{hits} of the twelve scored runs cleared the strict threshold. The median actual count was "
              f"{fmt(median(values(e, 'astra4')))}.",
              "All runs used the Ryzen 7 8700F under Windows 11. A pass found all 78,498 primes through "
              "1,000,000. Round zero is a separate one-second warm-up. Counts come from the timer. "
              "Rates divide each count by its reported time. Each lead is the median of paired "
              "percentage differences in rates. The log retains every launch, including warm-ups.",
              "## Eight workers", summary(e, FULL),
              f"The initial port won its screen with `{s['selected']}`. Widening the second index "
              f"with the same flags gave Clang a **{median(cast):+.2f}%** median gain over that build "
              f"and won {sum(x>0 for x in cast)}/12 comparisons. The two older entries reuse the "
              "previous Astra 3 executable and its Clang counterpart. The size entry is the smallest object in "
              "the new screen.",
              "The mask was 0, 2, 4, 6, 8, 10, 12, 14. Each build ran twice in each position. "
              "Every ordered pair of neighbours appeared twice within rounds. Bold counts clear "
              "the deadline after subtracting eight.", rounds(e, FULL)]
    for n, title in ((1, "One worker on CPU 6"), (16, "All sixteen logical CPUs")):
        scores += ["## " + title, summary(races[n], GROUPS[n][0]), rounds(races[n], GROUPS[n][0])]
    scores += ["## One change at a time",
               "These are twelve **one-second** rounds on logical CPU 8 using the independent C timer. "
               "Every invocation had 200 ms of warm-up. Each altered kernel has the same length as Astra 4. "
               "Each passed 9,368 checks and returned the same bitmap fingerprint. The operating system’s "
               "thread cycles include the driver. [Control code](diagnostics4.py) · "
               "[Measurements](results/diagnostics.jsonl)"]
    table = ["| Version | Median passes/s | Cycles/pass | Astra 4 rate lead | Astra wins |",
             "|---|---:|---:|---:|---:|"]
    for key in TESTS:
        r = row_stats(ctr, key)
        outcome = f"{r['delta']:+.2f}% | {r['wins']}/12" if key != "astra4" else "— | —"
        table.append(f"| {LABEL[key]} | {r['rate']:,.0f} | {median(series(ctr, key, cycles)):,.0f} | "
                     f"{outcome} |")
    scores += ["\n".join(table),
               "The singles control takes the original one-factor path for every job. The multiply control "
               "keeps paired jobs and replaces the address calculation with a second multiply from the queue. "
               "A three-byte no-op fills the space when one multiply replaces two address calculations. "
               "The masked control reads "
               "the output through the same masked loop on both sweeps. Its initial mask disables all reads. "
               "Each control is a whole code change, so these differences do not isolate the latency of a "
               "single instruction.",
               "## Clang qualification",
               "Each of the sixteen settings ran five times in shuffled order on CPU 6 with 200 ms of "
               "warm-up and 500 ms of timing. The wider index was a subsequent experiment with the "
               "winning flags. [Screen](results/screen.json) · [Additional builds](results/controls.json)"]
    table = ["| Name | Options after the common flags | Median passes/s | Code bytes | Constant bytes |",
             "|---|---|---:|---:|---:|"]
    for k in sorted(s["rates"], key=s["rates"].get, reverse=True):
        opt = s["flags"][k]
        args = " ".join(opt["flags"][5:])
        table.append(f"| {k} | `{args}` | {s['rates'][k]:,.0f} | {opt['code']:,} | {opt['constants']:,} |")
    scores += ["\n".join(table),
               "The common flags were `-std=c11 -march=native -Wall -Wextra -Werror`. "
               "Code sizes count object text including internal padding. Constant sizes count read-only data. "
               f"The wider-index build used {m['index4']['code']:,} code bytes and {m['index4']['constants']:,} "
               "constant bytes. Astra 4 used 12,065 and 478 respectively.",
               "## Verification",
               "Each new build passed the 523-limit Rust check, 9,368 reference checks, 40,192 boundary "
               "checks and 10,416 guard-page checks. We also checked every valid flag and both buffers’ "
               "canaries at every limit from 5 to 10,000,000 inclusive. " +
               " · ".join(f"[{NAMES[k]}](results/limits-{k}.jsonl)" for k in NEW),
               "## Development runs",
               "The [pilot log](results/pilots.json) retains the 25 five-second trials on the way to "
               "three million. The first crossing, 3,005,761, came from the 47,296-byte scratch version. "
               "The 33,984-byte version then reached 3,043,489 in a pilot. We fixed that kernel before "
               "the balanced series. None of the pilot counts enter the tables above."]
    return "\n\n".join(scores) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    file = HERE / "RESULTS.md"
    text = render()
    if p.parse_args().write:
        file.write_text(text, encoding="utf-8", newline="\n")
    else:
        check(file.read_text(encoding="utf-8") == text, "Recompute the results")
        pilots()
        print("All published Astra 4 tables match the measured runs.")
