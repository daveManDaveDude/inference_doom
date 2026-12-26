"""Put the six kernels on the same clock. Keep the selection runs separate."""
from datetime import datetime, timezone
import json
import os
import shutil
import subprocess as sp
import sys

from qualify import (HERE, OUT, PREV, RELEASE, V1, WIN, binary, clang, compile_c,
                     digest, require, sizes, test)
from prepare_record import COMMIT, RACE, TOOLS, old
from challenge import race

sys.path.insert(0, str(V1))
import build as cbuild
sys.path.pop(0)

SIX = ["astra", "matched", "upstream", "astra3", RACE, "astra2"]
PAIR = ["astra3", "matched"]
for name in ("matched", "upstream"):
    race.LABELS[name] = race.LABELS[race.ASTRA]  # identical Rust adapter

def orders(names):
    # A Williams design balances position and adjacent pairs within each block.
    offsets = [0, 1, 5, 2, 4, 3] if len(names) == 6 else [0, 1]
    rows = [[names[(i+j) % len(names)] for j in offsets] for i in range(len(names))]
    return rows * (12 // len(names))


def lines(exe):
    return sp.check_output([exe], text=True).strip().splitlines()


def link(name, obj, work, release):
    # A different external object must invalidate Cargo's existing link step.
    unique = OUT / f"{name}-{digest(obj)[:20]}.obj"
    shutil.copy2(obj, unique)
    for target, alias in (("astra", name), ("verify", "verify-" + name)):
        sp.run(["cargo", "rustc", "--locked", "--offline", "--release", "-p", RACE,
                "--bin", target, "--", "-C", f"link-arg={unique}"], cwd=work, check=True)
        shutil.copy2(binary(OUT / "target/release", target), binary(OUT, alias))
    checks = lines(binary(OUT, "verify-" + name))
    require(checks == release["verified"], name)
    return checks


def prepare():
    require(WIN, "Windows x64 only")
    release = json.loads((RELEASE / "manifest.json").read_text())
    prior = json.loads((old.OUT / "manifest.json").read_text())
    screen = json.loads((OUT / "screen.json").read_text())
    selected = screen["selected"]
    entry = screen["flags"][selected]
    obj = OUT / f"{selected}.obj"
    require(screen["source"] == digest(HERE / "matched.c") and
            screen["kernel"] == release["kernels"]["astra3"] and
            selected == max(screen["rates"], key=screen["rates"].get) and
            digest(obj) == entry["object"] and digest(binary(OUT, selected)) == entry["sha256"],
            "Rebuild and retest the control")
    for k in ("cpu", "platform", "rustc", "commit", "race_rs", "verified"):
        require(release[k] == prior[k], k)
    require(release["commit"] == cbuild.COMMIT == COMMIT, "Check upstream revision")
    for k in ("astra", "astra2", "astra3", RACE, "verify3"):
        folder, data = (RELEASE, release) if k in ("astra3", "verify3") else (old.OUT, prior)
        exe = binary(folder, k)
        require(digest(exe) == data["sha256"][k], k)
        shutil.copy2(exe, binary(OUT, k))
    require(lines(binary(OUT, "verify3")) == release["verified"], "Astra 3")

    cbuild.OUT.mkdir(parents=True, exist_ok=True)
    cbuild.adapter()  # checks the original C source hash before extraction
    upstream = OUT / "upstream.obj"
    flags = ["-std=c11", "-march=native", "-O3", "-ffast-math", "-mprefer-vector-width=256"]
    compile_c(*flags, "-I", cbuild.OUT, "-c", V1 / "upstream.c", "-o", upstream)
    require(sp.check_output([clang(), "--version"], text=True).splitlines()[0] == screen["compiler"],
            "Compiler changed")
    compile_c("-fuse-ld=lld", "race.obj", upstream, "-o", binary(OUT, "c-check"))
    require(test(binary(OUT, "c-check")) == test(binary(OUT, selected)) ==
            entry["verification"], "C checks")
    compile_c("-fuse-ld=lld", "-O3", "-std=c11", "-mxsave", "-I", V1, PREV / "edges.c",
              obj, "-o", binary(OUT, "edges"))
    require(lines(binary(OUT, "edges")) == release["boundaries"], "Boundary checks")
    print("C and C intrinsics verified. Checked the new port at boundaries and guard pages.",
          flush=True)

    work = RELEASE / "rust"
    src = work / RACE / "src"
    for file, h in {**release["runner"], "race.rs": release["race_rs"]}.items():
        require(digest(src / file) == h, file)
    local = TOOLS / "msvc/bin"
    if binary(local, "rustc").exists():
        os.environ["PATH"] = str(local) + os.pathsep + os.environ["PATH"]
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER"):
        os.environ.pop(key, None)
    require(sp.check_output(["rustc", "-Vv"], text=True).strip() == prior["rustc"],
            "Use the same Rust toolchain")
    os.environ["CARGO_HOME"] = str(OUT / "cargo-home")
    os.environ["CARGO_TARGET_DIR"] = str(OUT / "target")
    checks = {k: link(k, o, work, release) for k, o in (("matched", obj), ("upstream", upstream))}
    hashes = {k: digest(binary(OUT, k)) for k in SIX + ["verify3", "verify-matched", "verify-upstream"]}
    require(len(set(hashes.values())) == len(hashes), "Duplicate executables")
    info = {k: release[k] for k in ("cpu", "platform", "commit", "rustc", "cargo", "race_rs",
                                     "runner", "verified", "canaries", "boundaries")}
    info.update(sha256=hashes, kernels={**prior["kernels"], **release["kernels"]},
                rustflags=prior["rustflags"], compiler=screen["compiler"], checks=checks,
                qualification=digest(OUT / "screen.json"), selected=selected, matched=entry,
                upstream=dict(**sizes(upstream), flags=flags, source=cbuild.SHA256,
                              adapter=digest(V1 / "upstream.c"), object=digest(upstream)))
    return info


def run():
    log = OUT / "windows.jsonl"
    require(not log.exists(), f"Preserve earlier results, move {log} before running again")
    info = prepare()
    cores = race.physical_cores()
    cpus = sorted(group[0] for group in cores)
    require(len(cpus) == 8 and 6 in cpus and set(cpus) <= set(race.get_cpus()), "Check CPU mask")
    groups = [(cpus, SIX), ([6], PAIR)]
    with log.open("x", encoding="utf-8", newline="\n") as f:
        def save(data):
            f.write(json.dumps(data, separators=(",", ":")) + "\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), manifest=info, cores=cores,
                  seconds=5, warmup=1, rounds=12, orders={len(m): orders(k) for m, k in groups}))
        for mask, names in groups:
            print("CPUs", mask, flush=True)
            for i, order in enumerate([names] + orders(names)):
                row = {}
                for name in order:
                    result = race.measure(name, mask, 5 if i else 1, OUT)
                    save(dict(round=i, cpus=mask, **result))
                    row[name] = round(race.rate(result))
                print("Round", i, row, flush=True)
    print(log)


if __name__ == "__main__":
    run()
