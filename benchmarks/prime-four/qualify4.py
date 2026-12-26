"""Qualify the Clang port or reproduce the original selection with identical test binaries."""
import argparse
from random import Random
from statistics import median
import json

from build4 import (HERE, OUT, SOURCES, SCREEN, MANIFEST, FLAGS, DIGEST, COMPARISON, now, save,
                    require, digest, binary, cc, sizes, test, sample, c_rate, lines, clang)

OPTIONS = dict(FLAGS, auto_rows=["-O3", "-DAUTO_ROWS"], auto_gaps=["-O3", "-DAUTO_GAPS"],
               both_auto=["-O3", "-DAUTO_ROWS", "-DAUTO_GAPS"],
               compact=["-Os", "-DAUTO_ROWS", "-DAUTO_GAPS"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recorded", action="store_true",
                        help="use the original winner after checking all sixteen C test executables")
    recorded = parser.parse_args().recorded
    require(not SCREEN.exists(), "Preserve the previous screen")
    hand = json.loads(MANIFEST.read_text())
    require(hand["kernel"] == DIGEST and lines(binary(OUT, "verify-astra4")) == hand["verified"],
            "Build and verify the hand kernel first")
    for file, expected in hand["source"].items():
        require(digest(SOURCES / file) == expected, file)
    start = now()
    source = HERE / "matched4.c"
    driver = OUT / "race.obj"
    cc("-std=c11", "-O3", "-mxsave", "-c", SOURCES / "race.c", "-o", driver)
    flags = {}
    for key, opts in OPTIONS.items():
        args = ["-std=c11", "-march=native", "-Wall", "-Wextra", "-Werror", *opts]
        obj, exe = OUT / f"{key}.obj", binary(OUT, key)
        cc(*args, "-I", SOURCES, "-c", source, "-o", obj)
        cc("-fuse-ld=lld", driver, obj, "-Xlinker", "/Brepro", "-o", exe)
        flags[key] = dict(flags=args, **sizes(obj), sha256=digest(exe), object=digest(obj),
                          verification=test(exe))
        print(f"{key:13} {flags[key]['code']:6} instruction bytes including section padding", flush=True)
    info = dict(start=start, source=digest(source), common=digest(COMPARISON / "matched.c"),
                header=digest(SOURCES / "shared.h"), driver=digest(SOURCES / "race.c"),
                driver_object=digest(driver), kernel=DIGEST, compiler=lines(clang(), "--version")[0],
                flags=flags)
    if recorded:
        from report4 import DATA, check_recorded
        archive = DATA / "screen.json"
        info.update(recorded=digest(archive), selected=json.loads(archive.read_text())["selected"])
        check_recorded(info)
        save(SCREEN, info)
        print("All sixteen C test binaries match. Reusing the recorded winner", info["selected"])
        return
    rounds, ms, cpu = 5, 500, 6
    runs = []
    for r in range(rounds):
        order = list(OPTIONS)
        Random(8700 + r).shuffle(order)
        for key in order:
            runs.append(dict(round=r+1, name=key, **sample(binary(OUT, key), ms, cpu)))
        print("Completed short samples for round", r+1, flush=True)
    rates = {key: median(c_rate(row) for row in runs if row["name"] == key) for key in flags}
    winner = max(rates, key=rates.get)
    require(len({r["fingerprint"] for r in runs}) == 1, "Inconsistent fingerprints")
    save(SCREEN, dict(**info, cpu=cpu, warmup_ms=200, milliseconds=ms, rounds=rounds,
                      runs=runs, rates=rates, selected=winner))
    print("Qualified", winner, round(rates[winner]), "passes/s")


if __name__ == "__main__":
    main()
