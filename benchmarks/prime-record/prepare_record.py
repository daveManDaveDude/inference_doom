"""Link the measured Astra 3 bytes to the same Rust clock, allocator and workers."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

from kernel3 import DIGEST, PREV, ROOT, V1, literal, previous, require

sys.path.insert(0, str(PREV))
import prepare_next as old
from prepare_next import (COMMIT, OPEN, PRIOR, RACE, RUST, SRC, TOOLS, WIN, binary,
                          clang, digest, ensure_sources)
sys.path.pop(0)

OUT = ROOT / old.OUT.name
OBJ = OUT / ("sieve-" + DIGEST[:16] + (".obj" if WIN else ".o"))


def package(data):
    (OUT / "astra3.bin").write_bytes(data)
    if WIN:
        (OUT / "literal.S").write_text(
            '.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "astra3.bin"\n')
        sp.run([clang(), "-c", "literal.S", "-o", OBJ], cwd=OUT, check=True)
    else:
        sp.run(["objcopy", "-I", "binary", "-O", "elf64-x86-64", "-B", "i386:x86-64",
                "--set-section-alignment", ".data=64", "--rename-section",
                ".data=.text,alloc,load,readonly,code,contents", "--redefine-sym",
                "_binary_astra3_bin_start=sieve", "astra3.bin", OBJ], cwd=OUT, check=True)
    require(OBJ.read_bytes().count(data) == 1, "Wrapped bytes changed")


def compile_check(name, source):
    cc = [clang(), "-fuse-ld=lld", "-mxsave"] if WIN else ["gcc", "-D_GNU_SOURCE", "-Wl,-z,noexecstack"]
    exe = binary(OUT, name)
    sp.run([*cc, "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-I", V1,
            source, OBJ, "-o", exe], check=True)
    require(exe.read_bytes().count(literal()[0]) == 1, name)
    return exe


def main():
    if not (old.OUT / "manifest.json").is_file():
        sp.run([sys.executable, PREV / "prepare_next.py"], check=True)
    ensure_sources()
    prior = json.loads((old.OUT / "manifest.json").read_text())
    require(prior["commit"] == COMMIT and prior["kernels"]["astra2"] == previous.DIGEST,
            "Expected the Astra 2 comparison")
    OUT.mkdir(parents=True, exist_ok=True)
    data, labels = literal()
    package(data)
    for name in ("astra2", "verify2"):
        f = binary(old.OUT, name)
        require(digest(f) == prior["sha256"][name] and
                f.read_bytes().count(previous.literal()[0]) == 1, name)
        shutil.copy2(f, binary(OUT, name))

    local = TOOLS / ("msvc" if WIN else "rust") / "bin"
    if binary(local, "rustc").exists():
        os.environ["PATH"] = str(local) + os.pathsep + os.environ["PATH"]
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER"):
        os.environ.pop(key, None)
    require(sp.check_output(["rustc", "-Vv"], text=True).strip() == prior["rustc"],
            "Use the same rustc for both versions")
    os.environ["CARGO_HOME"] = str(OUT / "cargo-home")
    os.environ["CARGO_TARGET_DIR"] = str(OUT / "target")
    work = OUT / "rust"
    shutil.copytree(PRIOR / "rust", work, dirs_exist_ok=True)
    files = work / RACE / "src"
    for name in ("lib.rs", "race.rs", "cli.rs", "main.rs"):
        require((files / name).read_bytes() == (SRC / RUST / RACE / "src" / name).read_bytes(), name)
    require(digest(files / "race.rs") == prior["race_rs"], "Race source changed")
    for name, expected in prior["runner"].items():
        require(digest(files / name) == expected, name)
    for name in ("astra.rs", "verify.rs"):
        require((files / name).read_bytes() == (OPEN / name).read_bytes(), name)

    # The new packing instruction requires VBMI2. Only the startup check changes.
    adapter = files / "astra.rs"
    before = adapter.read_text()
    base = 'is_x86_feature_detected!("avx512bw")'
    require(before.count(base) == 1, "Unexpected CPU check")
    after = before.replace(base, 'is_x86_feature_detected!("avx512vbmi2")\n        && ' + base)
    after = after.replace("AVX-512F/BW,", "AVX-512F/BW/VBMI2,")
    require(before.split("pub struct PrimeSieve")[1] == after.split("pub struct PrimeSieve")[1],
            "Adapter changed inside the timed path")
    adapter.write_text(after)
    for name in ("astra", "verify"):
        sp.run(["cargo", "rustc", "--locked", "--offline", "--release", "-p", RACE,
                "--bin", name, "--", "-C", f"link-arg={OBJ}"], cwd=work, check=True)
        dest = binary(OUT, name + "3")
        shutil.copy2(binary(OUT / "target/release", name), dest)
        require(dest.read_bytes().count(data) == 1, f"Wrong kernel in {dest}")

    def verify(name, *args):
        output = sp.check_output([binary(OUT, name), *args], text=True).strip()
        print(output, flush=True)
        return output.splitlines()

    for name in ("verify3", "verify2"):
        require(verify(name) == prior["verified"], "Rust verification mismatch")
    compile_check("flags", V1 / "race.c")
    compile_check("edges", PREV / "edges.c")
    canaries = verify("flags", "--test")
    boundaries = verify("edges")
    require(canaries == prior["canaries"] and boundaries == prior["boundaries"], "C checks")
    info = {k: prior[k] for k in ("cpu", "platform", "commit", "race_rs", "rustc", "cargo", "verified")}
    info.update(kernels={"astra2": previous.DIGEST, "astra3": DIGEST},
                code_bytes=labels["@wheel"], kernel_bytes=len(data), canaries=canaries,
                boundaries=boundaries, runner={name: digest(files / name) for name in prior["runner"]},
                sha256={n: digest(binary(OUT, n)) for n in ("astra2", "astra3", "verify2", "verify3")})
    (OUT / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")
    print(f"Ready in {OUT}")


if __name__ == "__main__":
    main()
