"""Local GCC qualifying heat, one worker per entry, using the upstream timers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "build" / "primes"
SRC = OUT.with_name("primes-upstream")
COMMIT = "0bb2acaa5006a083af045c3f6462774bbd73387d"
DIGEST = "c59bdbd31c438b250e43612376038c63e19a80af64ae88201989462921a9a9fc"


def check_source():
    files = sorted((x for d in ("PrimeC", "PrimeCPP") for x in (SRC/d).rglob("*")
                    if x.suffix in (".h", ".hpp", ".cpp", ".c")), key=Path.as_posix)
    digest = hashlib.sha256()
    for x in files:
        digest.update(x.relative_to(SRC).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(x.read_bytes().replace(b"\r\n", b"\n")).digest())
    if digest.hexdigest() != DIGEST:
        raise SystemExit(f"Expected the C and C++ sources at {COMMIT} in {SRC}")


def entries():
    native = "-march=native -mtune=native "
    fast = native + "-Ofast -funroll-all-loops"
    van_dam = native + ("-Ofast -flto=auto -fwhole-program -std=c11 -fno-common "
                        "-ffreestanding -fno-ident -fno-asynchronous-unwind-tables "
                        "-fno-exceptions -fdata-sections -ffunction-sections -Wno-psabi "
                        "-DCOMPILE_TUNE -DCOMPILE_VERBOSE_LEVEL=2")
    yield "c2-wheel", "C/solution_2/sieve_8of30_msubra_extend.c", native + (
        "-pthread -O3 -ffast-math -fno-math-errno -fno-trapping-math -std=c11 -D_GNU_SOURCE"), "-t 1"
    yield "c5-extend", "C/solution_5/src/sieve_extend.c", van_dam, "--verbose 1"
    for name in ("primes_words", "primes_striped-block"):
        yield "c3-" + name, f"C/solution_3/{name}.c", fast, ""
    yield "cpp5", "CPP/solution_5/PrimeCPP_array.cpp", native + (
        "-pthread -O3 -ffast-math -fno-math-errno -fno-trapping-math -flto -std=c++17"), "-t 1"
    yield "c1", "C/solution_1/sieve.c", fast, "--size 1000000"
    yield "c4", "C/solution_4/sieve.c", native + "-Ofast -funroll-loops", "--size 1000000"
    for name in ("1of2", "8of30", "8of30_only_write_read_bits", "48of210",
                 "48of210_only_write_read_bits", "480of2310_only_write_read_bits",
                 "5760of30030_only_write_read_bits"):
        yield "c2-" + name, f"C/solution_2/sieve_{name}.c", fast, ""
    for name in ("base", "classic64", "classic8"):
        yield "c5-" + name, f"C/solution_5/src/sieve_{name}.c", van_dam, "--verbose 1"
    common = native + "-Ofast -pthread -std=c++17"
    yield "cpp1", "CPP/solution_1/PrimeCPP.cpp", common, ""
    for name in ("array", "mask"):
        yield "cpp2-" + name, f"CPP/solution_2/PrimeCPP_{name}.cpp", common, "-t 1 -l 1000000"
    for name in ("BASE", "WHEEL"):
        yield "cpp4-" + name, "CPP/solution_4/prime_cpp.cpp", native + (
            "-O3 -std=c++20 -pthread -funroll-all-loops -fconstexpr-loop-limit=10000000 "
            "-fconstexpr-ops-limit=1000000000 -DRUN_" + name), ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="restrict to specific build names")
    args = parser.parse_args()
    check_source()
    OUT.mkdir(parents=True, exist_ok=True)
    os.sched_setaffinity(0, {0})  # C5 also requests CPU 0 internally
    results = {"commit": COMMIT, "source_digest": DIGEST, "cpu": 0,
               "gcc": sp.check_output(["gcc", "--version"], text=True).splitlines()[0],
               "entries": {}}
    output = OUT / ("subset.json" if args.names else "screen.json")
    for name, rel, flags, options in entries():
        if args.names and name not in args.names:
            continue
        print("Building", name, flush=True)
        cmd = ["g++" if rel.endswith(".cpp") else "gcc", *flags.split(),
               "Prime" + rel, "-o", str(OUT/name), "-lm"]
        if name == "cpp5":
            # GCC needs this attribute before the function definition.
            temp = OUT / "cpp5.cpp"
            fixed, changes = re.subn(r"(static inline void apply_.*\)) ATTR_ALWAYS_INLINE",
                                     r"ATTR_ALWAYS_INLINE \1", (SRC/cmd[-4]).read_text())
            if changes != 2:
                raise ValueError("Unexpected attribute layout")
            temp.write_text(fixed)
            cmd[-4] = str(temp)
        if name.startswith("cpp4"):
            # Skip the preceding multi-worker races, leaving the serial runners intact.
            temp = OUT / "cpp4.cpp"
            original = SRC/cmd[-4]
            temp.write_text(original.read_text().replace("bool parallelize = true",
                                                         "bool parallelize = false"))
            cmd[-4] = str(temp)
            cmd += ["-I", str(original.parent)]
        sp.run(cmd, cwd=SRC, check=True)
        run = sp.run([str(OUT/name), *options.split()], capture_output=True, text=True, timeout=120)
        lines = re.sub(r"\x1b\[[0-9;]*m", "", run.stdout + "\n" + run.stderr).strip().splitlines()
        valid = [line for line in lines if re.search(r";\d+;[\d.]+;1;.*faithful=yes", line)]
        print("\n".join(valid or lines), flush=True)
        results["entries"][name] = {
            "source": "Prime" + rel, "flags": flags, "args": options, "exit": run.returncode,
            "output": lines, "single": valid,
        }
        output.write_text(json.dumps(results, indent=2) + "\n")
        if not valid or run.returncode != (78498 % 256 if name.startswith(("cpp2", "cpp5")) else 0):
            raise RuntimeError((name, lines))


if __name__ == "__main__":
    main()
