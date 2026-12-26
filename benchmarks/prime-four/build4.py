"""Build the literal kernel, the common drivers and the Clang control for Astra 4."""
from datetime import datetime, timezone
import json
import os
import shutil
import subprocess as sp
import sys

from kernel4 import (HERE, OUT, RECORD, COMPARISON, PREV, V1, DIGEST, WORK, kernel3,
                     literal, require)

sys.path[:0] = [str(RECORD), str(COMPARISON)]
from prepare_record import (OUT as RELEASE, RACE, TOOLS, COMMIT, WIN, clang, digest, binary)
from challenge import race
from qualify import FLAGS, sizes, test, sample, c_rate
del sys.path[:2]

OBJ = OUT / ("astra4-" + DIGEST[:16] + ".obj")
MANIFEST = OUT / "hand.json"
SCREEN = OUT / "screen.json"
SOURCES = OUT / "include"


def now():
    return datetime.now(timezone.utc).isoformat()


def save(file, data):
    with file.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def lines(exe, *args):
    return sp.check_output([exe, *args], text=True).strip().splitlines()


def cc(*args):
    sp.run([clang(), *args], cwd=OUT, check=True)


def prior():
    if not (RELEASE / "manifest.json").is_file():
        sp.run([sys.executable, RECORD / "prepare_record.py"], check=True)
    data = json.loads((RELEASE / "manifest.json").read_text())
    require(data["commit"] == COMMIT and data["kernels"]["astra3"] == kernel3.DIGEST,
            "Wrong upstream checkout or Astra 3")
    for name in ("astra3", "verify3"):
        require(digest(binary(RELEASE, name)) == data["sha256"][name], name)
    return data


def include_files():
    # The helpers are extracted verbatim so the first experiment remains reproducible.
    SOURCES.mkdir(parents=True, exist_ok=True)
    for src in (V1 / "race.c", PREV / "edges.c", PREV / "limits.c"):
        shutil.copyfile(src, SOURCES / src.name)
    header = (V1 / "race.h").read_text()
    require(header.count("(17024 + 4 * 768)") == 1, "Unexpected scratch definition")
    (SOURCES / "race.h").write_text(header.replace("(17024 + 4 * 768)", str(WORK)),
                                    encoding="ascii", newline="\n")
    original = (COMPARISON / "matched.c").read_text()
    common = original[original.index('#include "race.h"'):original.index("static Tile tile(")]
    common += original[original.index("static inline uint64_t spread("):original.index("void ABI sieve(")]
    (SOURCES / "shared.h").write_text(common, encoding="ascii", newline="\n")


def rust_sources(old):
    path = OUT / "rust"
    shutil.copytree(RELEASE / "rust", path, dirs_exist_ok=True)
    src = path / RACE / "src"
    for file, h in {**old["runner"], "race.rs": old["race_rs"]}.items():
        require(digest(src / file) == h, file)
    adapter = src / "astra.rs"
    before = adapter.read_text()
    tag = 'is_x86_feature_detected!("avx512vbmi2")'
    check = "\n        && ".join(f'is_x86_feature_detected!("{x}")'
                                for x in ("gfni", "avx512vl", "avx512vbmi", "avx512vbmi2"))
    original = "(17_024 + 4 * 768)"
    require(before.count(tag) == before.count(original) == 1, "Unexpected adapter")
    new = before.replace(tag, check).replace(original, str(WORK))
    new = new.replace("AVX-512F/BW/VBMI2,", "AVX-512F/BW/VL/VBMI/VBMI2, GFNI,")
    require(before.split("pub struct PrimeSieve")[1] == new.split("pub struct PrimeSieve")[1],
            "Timed adapter code changed")
    adapter.write_text(new, encoding="utf-8", newline="\n")
    return digest(adapter)


def rust_env(old):
    env = {k: v for k, v in os.environ.items()
           if k not in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER")}
    local = TOOLS / "msvc/bin"
    if binary(local, "rustc").exists():
        env["PATH"] = str(local) + os.pathsep + env["PATH"]
        # Windows resolves the initial executable before using the child's environment.
        os.environ["PATH"] = env["PATH"]
    require(sp.check_output(["rustc", "-Vv"], text=True, env=env).strip() == old["rustc"],
            "Use the same Rust toolchain")
    env.update(CARGO_HOME=str(OUT / "cargo-home"), CARGO_TARGET_DIR=str(OUT / "target"))
    return env


def link(name, obj, old, work=None):
    env = rust_env(old)
    unique = OUT / f"link-{name}-{digest(obj)[:20]}.obj"
    shutil.copyfile(obj, unique)
    for target, alias in (("astra", name), ("verify", "verify-" + name)):
        sp.run(["cargo", "rustc", "--quiet", "--locked", "--offline", "--release", "-p", RACE,
                "--bin", target, "--", "-C", f"link-arg={unique}"], cwd=work or OUT / "rust",
               env=env, check=True)
        dest = binary(OUT, alias)
        shutil.copy2(binary(OUT / "target/release", target), dest)
        if name == "astra4":
            require(dest.read_bytes().count(literal()[0]) == 1, f"Linked bytes in {alias}")
    verified = lines(binary(OUT, "verify-" + name))
    require(verified == old["verified"], name)
    return verified


def checker(source, name, obj):
    exe = binary(OUT, name)
    cc("-fuse-ld=lld", "-std=c11", "-O3", "-mxsave", "-Wall", "-Wextra", "-Werror",
       "-I", SOURCES, SOURCES / source, obj, "-Xlinker", "/Brepro", "-o", exe)
    if obj == OBJ:
        require(exe.read_bytes().count(literal()[0]) == 1, source)
    return exe


def tests(name, obj, old):
    verified = link(name, obj, old)
    flags = checker("race.c", name + "-clock", obj)
    canaries = [test(flags)]
    edges = lines(checker("edges.c", name + "-edges", obj))
    require(canaries == old["canaries"] and edges == old["boundaries"], name)
    print("\n".join(verified + canaries + edges), flush=True)
    return dict(verified=verified, canaries=canaries, boundaries=edges, object=digest(obj),
                sha256={k: digest(binary(OUT, k)) for k in (name, "verify-" + name, name + "-clock")})


def main():
    require(WIN, "Use Windows x64")
    require(not MANIFEST.exists(), "Preserve the previous build directory")
    start = now()
    old = prior()
    OUT.mkdir(parents=True, exist_ok=True)
    include_files()
    adapter = rust_sources(old)
    blob, pos = literal()
    (OUT / "astra4.bin").write_bytes(blob)
    (OUT / "literal.S").write_text(
        '.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "astra4.bin"\n', encoding="ascii")
    cc("-c", "literal.S", "-o", OBJ)
    require(OBJ.read_bytes().count(blob) == 1, "Object bytes")
    info = tests("astra4", OBJ, old)
    info.update(start=start, kernel=DIGEST, code_bytes=pos["@wheel"], kernel_bytes=len(blob),
                work=WORK, adapter=adapter, race_rs=old["race_rs"], rustc=old["rustc"],
                compiler=lines(clang(), "--version")[0], commit=COMMIT,
                source={p.name: digest(p) for p in sorted(SOURCES.iterdir()) if p.is_file()})
    save(MANIFEST, info)
    print("Astra 4 ready in", OUT)


if __name__ == "__main__":
    main()
