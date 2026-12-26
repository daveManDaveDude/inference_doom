"""Separate exhibition for the precomputed leaders, on Linux. Never rank these as live sieves."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
from statistics import median

from prepare import CPP, D, LISP, SRC, ROOT, TOOLS, ensure_sources
from race import get_cpus, launch

LOCAL = TOOLS/"local"
BIN = LOCAL/"usr/bin"
LIB = LOCAL/"usr/lib/x86_64-linux-gnu"
D_NAME = "BradleyChatha-MultistaticThreads-SieveRTCT_Cheatiness-1bit"
LISP_NAME = "mayerrobert-cl-hashdot"
CPP_NAME = "flo80_pol_constexpr"


def compiler(name, fallback=None):
    path = BIN/name
    if path.is_file():
        return str(path)
    exe = shutil.which(name) or (fallback and shutil.which(fallback))
    if not exe:
        raise FileNotFoundError(name)
    return exe


def build():
    ensure_sources()
    if LIB.exists():
        os.environ["LD_LIBRARY_PATH"] = str(LIB) + os.pathsep + os.environ.get("LD_LIBRARY_PATH", "")
    if (LOCAL/"usr/lib/sbcl").exists():
        os.environ["SBCL_HOME"] = str(LOCAL/"usr/lib/sbcl")
    sbcl, ldc, clang = compiler("sbcl"), compiler("ldc2"), compiler("clang++-17", "clang++")
    ldflags = []
    if (LOCAL/"etc/ldc2.conf").is_file():
        config = ROOT/"ldc2.conf"
        config.write_text((LOCAL/"etc/ldc2.conf").read_text().replace("/usr/", str(LOCAL)+"/usr/"))
        ldflags = ["--conf="+str(config), "-L-L"+str(LIB)]
    sp.run([ldc, *ldflags, "-J"+str(SRC/D/"views"), "-O3", "-release", "-boundscheck=off",
            "-mcpu=native", "-ffast-math", SRC/D/"source/app.d", "-of=bradley"], cwd=ROOT, check=True)
    sp.run([clang, "-pthread", "-O3", "-m64", "-mtune=native", "-std=c++20",
            "-fconstexpr-steps=1000000000", "-fconstexpr-depth=100000000",
            SRC/CPP/"PrimeCPP_CONSTEXPR.cpp", "-o", "flo80"], cwd=ROOT, check=True)
    versions = [sp.check_output([p, "--version"], cwd=ROOT, text=True).splitlines()[0]
                for p in (sbcl, ldc, clang)]
    return versions, {
        D_NAME: [ROOT/"bradley", "-m=leaderboard"],
        LISP_NAME: [sbcl, "--script", SRC/LISP/"PrimeSieve.lisp"],
        CPP_NAME: [ROOT/"flo80"],
    }


def summarize(path):
    data = json.loads(path.read_text())
    for name in (LISP_NAME, D_NAME, CPP_NAME):
        series = [r for r in data["runs"] if r["name"] == name]
        scores = [r["loops_per_sec"] for r in series if r["loops_per_sec"] is not None]
        score = f"{median(scores):,.0f}/s" if scores else "no usable upstream count"
        print(f"{name} {score} ({len(scores)}/{len(series)} usable)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--file", type=Path, default=ROOT/"precomputed.json")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    if args.read:
        summarize(args.file)
        return
    if args.file.exists() or args.rounds < 1:
        parser.error("choose a fresh output path and a positive round count")
    versions, commands = build()
    print(versions, flush=True)
    data = dict(compilers=versions, runs=[])
    for i in range(args.rounds):
        order = list(commands)
        start = i % len(order)
        for name in order[start:]+order[:start]:
            cpus = [6] if name == LISP_NAME else get_cpus()
            stdout, stderr, wall = launch(commands[name], cpus)
            rows = [line for line in stdout.splitlines() if ";algorithm=" in line]
            details = [line for line in (stderr+"\n"+stdout).splitlines() if "Valid:" in line]
            line = next(s for s in rows if s.startswith(name+";") and int(s.split(";")[3]) == len(cpus))
            validation = details[rows.index(line)]
            _, passes, elapsed, _, tags = line.split(";")
            good = "78498" in validation and validation.endswith(("Valid: true", "Valid: yes", "Valid: 1"))
            # flo80 prints a signed int, which can turn negative on fast multicore machines.
            usable = good and int(passes) > 0 and float(elapsed) >= 5 and "faithful=no" in tags
            record = dict(round=i+1, name=name, result=line, validation=validation,
                          loops_per_sec=int(passes)/float(elapsed) if usable else None,
                          program_wall_s=round(wall, 5), cpus=cpus, stdout=stdout, stderr=stderr)
            data["runs"].append(record)
            args.file.write_text(json.dumps(data, indent=2)+"\n")
            print(line, validation, flush=True)
    summarize(args.file)


if __name__ == "__main__":
    main()
