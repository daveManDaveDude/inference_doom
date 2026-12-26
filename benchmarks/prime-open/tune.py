"""Vary compiler flags on untouched sources, then freeze a challenger for each platform."""
import json
import os
from pathlib import Path
import random
import shutil
from statistics import median
import subprocess as sp
import tempfile

from prepare import (HERE, OUT, RUST as RUST_SOURCE, SRC, SOURCE, FLAGS, TOOLS,
                     WIN, digest, ensure_sources)
from race import measure, rate, RUST, ASTRA, C, SUFFIX

WORK = OUT/"challengers"
FINAL = WORK/"final"
CPU = 6
NATIVE = "-C target-cpu=native"
W256 = "-C target-feature=+prefer-256-bit"
NO_SLP = "-C no-vectorize-slp"
OPTIONS = {
    "release": NATIVE,
    "no-slp": f"{NATIVE} {NO_SLP}",
    "prefer256": f"{NATIVE} {W256}",
    "prefer256-no-slp": f"{NATIVE} {W256} {NO_SLP}",
    "width32": f"{NATIVE} -C llvm-args=-force-vector-width=32",
    "width64": f"{NATIVE} -C llvm-args=-force-vector-width=64",
    "unroll50": f"{NATIVE} -C llvm-args=-unroll-threshold=50",
    "unroll600": f"{NATIVE} -C llvm-args=-unroll-threshold=600",
    "zen3": "-C target-cpu=znver3",
    "opt2": f"{NATIVE} -C opt-level=2",
    "pgo": f"{NATIVE} -C profile-use=sieve.profdata",
}
if WIN:
    # Follow the best Linux target onto Windows and re-screen locally.
    ZEN3 = OPTIONS["zen3"]
    OPTIONS = {
        "release": NATIVE,
        "opt2": OPTIONS["opt2"],
        "no-slp": OPTIONS["no-slp"],
        "zen3": ZEN3,
        "zen3-no-slp": f"{ZEN3} {NO_SLP}",
        "zen3-opt2": f"{ZEN3} -C opt-level=2",
        "zen3-unroll50": f"{ZEN3} -C llvm-args=-unroll-threshold=50",
        "zen3-unroll600": f"{ZEN3} -C llvm-args=-unroll-threshold=600",
    }
GCC_EXTRA = [] if WIN else ["-mprefer-vector-width=256", "-fno-tree-slp-vectorize"]


def cargo(flags, name=RUST):
    flags = flags.replace("profile-use=sieve.profdata", f"profile-use={WORK/'sieve.profdata'}")
    env = dict(os.environ, RUSTFLAGS=flags, CARGO_TARGET_DIR=str(WORK/"target"),
               CARGO_HOME=str(WORK/"cargo-home"))
    args = ["cargo", "rustc", "--offline", "--release", "-p", RUST, "--bin", name]
    if name == "verify":
        obj = OUT/("astra.obj" if WIN else "astra.o")
        args.extend(["--", "-C", f"link-arg={obj}"])
    sp.run(args, cwd=WORK/"rust", env=env, check=True)
    return WORK/"target/release"/(name+SUFFIX)


def profile():
    sysroot = Path(sp.check_output(["rustc", "--print", "sysroot"], text=True).strip())
    tool = sysroot/"lib/rustlib/x86_64-unknown-linux-gnu/bin/llvm-profdata"
    os.environ["LD_LIBRARY_PATH"] = str(sysroot/"lib") + os.pathsep + os.environ.get("LD_LIBRARY_PATH", "")
    if not tool.is_file():
        raise RuntimeError("Install the matching llvm-tools-preview Rust component for the PGO heat")
    raw = Path(tempfile.mkdtemp(dir=WORK, prefix="training-"))
    instrumented = cargo(f"{NATIVE} -C profile-generate={raw}")
    sp.run([instrumented, "--threads", "1", "--seconds", "2"], check=True,
           env=dict(os.environ, LLVM_PROFILE_FILE=str(raw/"training.profraw")))
    sp.run([tool, "merge", "-o", WORK/"sieve.profdata", *raw.glob("*.profraw")], check=True)


def main():
    if (FINAL/"runs.jsonl").is_file():
        raise SystemExit("Use a fresh build directory for the tuning control")
    ensure_sources()
    local = TOOLS/("msvc/bin" if WIN else "rust/bin")
    if (local/("rustc"+SUFFIX)).exists():
        os.environ["PATH"] = str(local)+os.pathsep+os.environ["PATH"]
    for k in ("CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER"):
        os.environ.pop(k, None)
    FINAL.mkdir(exist_ok=True, parents=True)
    shutil.copytree(SRC/RUST_SOURCE, WORK/"rust", dirs_exist_ok=True)
    manifest = json.loads((OUT/"manifest.json").read_text())
    if sp.check_output(["rustc", "-Vv"], text=True).strip() != manifest["rustc"]:
        raise ValueError("Compiler differs from stock race")
    if not WIN:
        profile()
    rust, astra, verify = (name+SUFFIX for name in (RUST, ASTRA, "verify"))
    hashes = {}
    for tag, flags in OPTIONS.items():
        dest = WORK/tag
        dest.mkdir(exist_ok=True)
        # Use the measured stock binary itself as the control.
        built = OUT/rust if tag == "release" else cargo(flags)
        shutil.copy2(built, dest/rust)
        output = sp.check_output([dest/rust, "--check"], text=True)
        if output.strip() != "limit=1000000, count=78498":
            raise ValueError(tag)
        hashes[tag] = digest(dest/rust)
    scores = {tag: [] for tag in OPTIONS}
    rng = random.Random(8700)
    rows = []
    order = list(scores)
    for i in range(4):
        rng.shuffle(order)
        for tag in order:
            result = measure(RUST, [CPU], 1, WORK/tag)
            rows.append(dict(round=i, variant=tag, **result))
            if i:
                scores[tag].append(rate(result))
        print("Compiler screen", i, flush=True)
    best = max(scores, key=lambda key: median(scores[key]))
    data = dict(cpu=CPU, options=OPTIONS, sha256=hashes, rows=rows, selected=best)
    (WORK/"screen.json").write_text(json.dumps(data, indent=2)+"\n")
    for name in sorted(scores, key=lambda s: -median(scores[s])):
        print(f"{name:20} {median(scores[name]):,.0f}/s")
    print("Selected", best, flush=True)
    shutil.copy2(WORK/best/rust, FINAL/rust)
    shutil.copy2(OUT/astra, FINAL/astra)
    if not WIN:
        sp.run(["gcc", *FLAGS, *GCC_EXTRA, SOURCE, "-o", FINAL/C, "-lm", "-lpthread"], check=True)
    # Recheck the selected Rust build against the independent reference.
    package = WORK/"rust/cokieminer-sieve"
    for name in ["astra.rs", "verify.rs"]:
        shutil.copy2(HERE/name, package/"src"/name)
    with (package/"Cargo.toml").open("a") as toml:
        toml.write('\n[[bin]]\nname="verify"\npath="src/verify.rs"\n')
    shutil.copy2(cargo(OPTIONS[best], "verify"), FINAL/verify)
    if sp.check_output([FINAL/verify], text=True).splitlines() != manifest["verified"]:
        raise ValueError("Verification mismatch")
    manifest["tuning"] = dict(rust=best, rustflags=OPTIONS[best], gcc_extra=GCC_EXTRA)
    manifest["sha256"] = {name: digest(FINAL/(name+SUFFIX)) for name in manifest["sha256"]}
    (FINAL/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    main()
