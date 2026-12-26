"""Re-link the original Rust race harness with the second hand-written kernel."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

from kernel import DIGEST, HERE, ROOT, V1, literal, read_hex, require

OPEN = HERE.parent/"prime-open"
sys.path.insert(0, str(OPEN))
from prepare import (COMMIT, KERNEL, OUT as PRIOR, RUST, SRC, SUFFIX, TOOLS, WIN,
                     digest, ensure_sources)
sys.path.pop(0)

OUT = ROOT/PRIOR.name
TUNING = "-C target-cpu=znver3" + (" -C llvm-args=-unroll-threshold=50" if WIN else "")
RACE = "cokieminer-sieve"


def clang():
    location = Path(r"C:\Program Files\Microsoft Visual Studio")
    return shutil.which("clang") or next(location.glob("*/*/VC/Tools/Llvm/x64/bin/clang.exe"))


def package(data):
    # Wrap the literal byte stream in a linkable container. No instructions are
    # specified to Clang. Key the object by content to invalidate Cargo's cache.
    (OUT/"astra2.bin").write_bytes(data)
    obj = OUT/("sieve-"+DIGEST[:16]+(".obj" if WIN else ".o"))
    if WIN:
        (OUT/"literal.S").write_text('.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "astra2.bin"\n')
        sp.run([clang(), "-c", "literal.S", "-o", obj], cwd=OUT, check=True)
    else:
        sp.run(["objcopy", "-I", "binary", "-O", "elf64-x86-64", "-B", "i386:x86-64",
                "--set-section-alignment", ".data=64", "--rename-section",
                ".data=.text,alloc,load,readonly,code,contents", "--redefine-sym",
                "_binary_astra2_bin_start=sieve", "astra2.bin", obj], cwd=OUT, check=True)
    require(obj.read_bytes().count(data) == 1, "Object changed the kernel")
    return obj


def binary(directory, name):
    return directory/(name+SUFFIX)


def main():
    if not (PRIOR/"manifest.json").is_file():
        sp.run([sys.executable, OPEN/"prepare.py"], check=True)
    ensure_sources()
    previous = json.loads((PRIOR/"manifest.json").read_text())
    require((previous["commit"], previous["kernel"]) == (COMMIT, KERNEL), "Baseline mismatch")
    OUT.mkdir(exist_ok=True, parents=True)
    data, labels = literal()
    obj = package(data)
    old = read_hex(V1/"astra.hex")
    for name in ("astra", "verify"):
        f = binary(PRIOR, name)
        require(digest(f) == previous["sha256"][name] and f.read_bytes().count(old) == 1, name)
        shutil.copy2(f, binary(OUT, name))

    local = TOOLS/("msvc" if WIN else "rust")/"bin"
    if binary(local, "rustc").exists():
        os.environ["PATH"] = str(local) + os.pathsep + os.environ["PATH"]
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER"):
        os.environ.pop(key, None)
    require(sp.check_output(["rustc", "-Vv"], text=True).strip() == previous["rustc"],
            "Use the same rustc for both Astra builds")
    os.environ["CARGO_HOME"] = str(OUT/"cargo-home")
    os.environ["CARGO_TARGET_DIR"] = str(OUT/"target")
    # The baseline preparation step created the two adapter targets. Read its
    # workspace without writing to the original target or changing source.
    work = PRIOR/"rust"
    files = work/RACE/"src"
    for name in ("lib.rs", "race.rs", "cli.rs", "main.rs"):
        require((files/name).read_bytes() == (SRC/RUST/RACE/"src"/name).read_bytes(), name)
    for name in ("astra.rs", "verify.rs"):
        require((files/name).read_bytes() == (OPEN/name).read_bytes(), name)
    require(digest(files/"race.rs") == previous["race_rs"], "Runner source changed")

    def cargo(name, dest, extra=(), **flags):
        sp.run(["cargo", "rustc", "--locked", "--offline", "--release", "-p", RACE,
                "--bin", name, *extra], cwd=work, check=True, env=dict(os.environ, **flags))
        shutil.copy2(binary(OUT/"target/release", name), binary(OUT, dest))

    for name in ("astra", "verify"):
        cargo(name, name+"2", ("--", "-C", f"link-arg={obj}"))
        require(binary(OUT, name+"2").read_bytes().count(data) == 1, f"Wrong kernel in {name}2")

    # Prefer the exact previously measured tuned executable on this machine.
    tuned = PRIOR/"challengers/final"
    if (tuned/"manifest.json").is_file():
        saved = json.loads((tuned/"manifest.json").read_text())
        require(saved["tuning"]["rustflags"] == TUNING and saved["commit"] == COMMIT and
                saved["race_rs"] == previous["race_rs"] and saved["rustc"] == previous["rustc"] and
                digest(binary(tuned, RACE)) == saved["sha256"][RACE], "Tuned Rust mismatch")
        shutil.copy2(binary(tuned, RACE), binary(OUT, RACE))
    else:
        cargo(RACE, RACE, RUSTFLAGS=TUNING)

    def verify(name, *args):
        out = sp.check_output([binary(OUT, name), *args], text=True)
        print(out.strip(), flush=True)
        return out.strip().splitlines()

    for name in ("verify", "verify2"):
        require(verify(name) == previous["verified"], "Inconsistent Rust verification")
    # The C reference independently checks each valid bit and both allocations.
    cc = [clang(), "-fuse-ld=lld", "-mxsave"] if WIN else ["gcc", "-D_GNU_SOURCE", "-Wl,-z,noexecstack"]
    for name in ("flags", "edges"):
        src = V1/"race.c" if name == "flags" else HERE/"edges.c"
        sp.run([*cc, "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-I", V1,
                src, obj, "-o", binary(OUT, name)], check=True)
    manifest = {k: previous[k] for k in ("cpu", "platform", "commit", "race_rs", "rustc", "cargo")}
    manifest.update(verified=previous["verified"], canaries=verify("flags", "--test"),
                    boundaries=verify("edges"), rustflags=TUNING, kernels={"astra": KERNEL, "astra2": DIGEST},
                    kernel_bytes=len(data), code_bytes=labels["@wheel"],
                    runner={name: digest(files/name) for name in ("astra_main.rs", "astra.rs", "cli.rs")},
                    sha256={name: digest(binary(OUT, name)) for name in ("astra", "astra2", RACE, "verify", "verify2")})
    (OUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(f"Ready in {OUT}")


if __name__ == "__main__":
    main()
