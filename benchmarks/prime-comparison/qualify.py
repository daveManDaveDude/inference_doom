"""Choose the Clang control before the independent, five-second Windows races."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
from statistics import median
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prime-record"))
from kernel3 import DIGEST, V1, PREV, require, literal
from prepare_record import OUT as RELEASE, ROOT, WIN, clang, digest, binary

OUT = ROOT.with_name("prime-comparison") / "windows"
FLAGS = {
    "O3": ["-O3"],
    "O2": ["-O2"],
    "Os": ["-Os"],
    "Oz": ["-Oz"],
    "prefer256": ["-O3", "-mprefer-vector-width=256"],
    "noSLP": ["-O3", "-fno-slp-vectorize"],
    "simple": ["-O3", "-fno-slp-vectorize", "-fno-unroll-loops"],
    "noauto": ["-O3", "-fno-unroll-loops"],
    "unroll50": ["-O3", "-mllvm", "-unroll-threshold=50"],
    "unroll600": ["-O3", "-mllvm", "-unroll-threshold=600"],
    "cmov": ["-O3", "-fno-slp-vectorize", "-mllvm", "-x86-cmov-converter=false"],
    "cmov_simple": ["-O3", "-fno-slp-vectorize", "-fno-unroll-loops",
                    "-mllvm", "-x86-cmov-converter=false"],
}


def compile_c(*args):
    sp.run([clang(), *args], cwd=OUT, check=True)


def sizes(obj):
    tool = Path(clang()).parent / "llvm-objdump.exe"
    report = sp.check_output([tool, "-h", obj], text=True)
    sections = re.findall(r"^\s*\d+\s+(\.text|\.rdata)\s+([0-9a-f]+)", report, re.M)
    def total(kind):
        return sum(int(size, 16) for name, size in sections if name == kind)
    return dict(code=total(".text"), constants=total(".rdata"))


def test(exe):
    result = sp.check_output([exe, "--test"], text=True).strip()
    require(result == "Verified 9368 passes against Eratosthenes with canaries and two fills", result)
    return result


def sample(exe, milliseconds, cpu):
    row = sp.check_output([exe, "1000000", str(milliseconds), str(cpu)], text=True).strip()
    n, passes, seconds, count, fingerprint, cycles = row.split(",")
    require(n == "1000000" and count == "78498" and int(passes) > 0
            and float(seconds) >= milliseconds/1000, row)
    return dict(passes=int(passes), seconds=float(seconds), primes=int(count),
                fingerprint=fingerprint, thread_cycles=int(cycles))


def c_rate(obs):
    return obs["passes"] / obs["seconds"]


def build():
    require(WIN, "Use Windows x64 with the original Astra 3 installation")
    OUT.mkdir(parents=True, exist_ok=True)
    release = json.loads((RELEASE / "manifest.json").read_text())
    require(release["kernels"]["astra3"] == DIGEST and
            digest(binary(RELEASE, "verify3")) == release["sha256"]["verify3"], "Wrong prior build")
    sp.run([binary(RELEASE, "verify3")], check=True)
    compile_c("-std=c11", "-O3", "-mxsave", "-c", V1 / "race.c", "-o", "race.obj")
    info = {}
    for key, flags in FLAGS.items():
        args = ["-std=c11", "-march=native", "-Wall", "-Wextra", "-Werror", *flags]
        obj, exe = OUT / f"{key}.obj", binary(OUT, key)
        compile_c(*args, "-I", V1, "-c", HERE / "matched.c", "-o", obj)
        compile_c("-fuse-ld=lld", "race.obj", obj, "-Xlinker", "/Brepro", "-o", exe)
        info[key] = dict(flags=args, **sizes(obj), sha256=digest(exe), object=digest(obj),
                         verification=test(exe))
        print(f"{key:14} text {info[key]['code']:5}  data {info[key]['constants']:4}  checks passed",
              flush=True)
    return info


def main():
    results = OUT / "screen.json"
    require(not results.exists(), "Keep the previous log or choose a fresh build directory")
    start = datetime.now(timezone.utc).isoformat()
    info = build()
    cpu = 6
    runs = []
    for i in range(5):
        order = list(FLAGS)
        Random(8700+i).shuffle(order)
        for key in order:
            runs.append(dict(round=i+1, name=key, **sample(binary(OUT, key), 500, cpu)))
    require(len({r["fingerprint"] for r in runs}) == 1, "Inconsistent compiler outputs")
    rates = {k: median(c_rate(r) for r in runs if r["name"] == k) for k in info}
    selected = max(rates, key=rates.get)
    manifest = dict(start=start, source=digest(HERE / "matched.c"), driver=digest(V1 / "race.c"),
                    driver_object=digest(OUT / "race.obj"), kernel=sha256(literal()[0]).hexdigest(),
                    compiler=sp.check_output([clang(), "--version"], text=True).splitlines()[0],
                    cpu=cpu, flags=info, rounds=5, milliseconds=500, warmup_ms=200,
                    selected=selected, rates=rates, runs=runs)
    results.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Winner", selected, sorted(rates.items(), key=lambda kv: -kv[1]))


if __name__ == "__main__":
    main()
