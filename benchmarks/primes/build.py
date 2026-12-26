"""Build the separate sieve binaries. Run with Python 3.10+ from any directory."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp

from screen import HERE, OUT, SRC, COMMIT

SOURCE = SRC / "PrimeC/solution_2/sieve_8of30_msubra_extend.c"
SHA256 = "3ed6668dc25ca876ed638df4158dcb6bbe32ba074001bee0f04c751eb8e42205"
FLAGS = ("-march=native -mtune=native -pthread -O3 -ffast-math -fno-math-errno "
         "-fno-trapping-math -std=c11 -D_GNU_SOURCE").split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def adapter():
    data = SOURCE.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Wrong source. Expected {SOURCE} from {COMMIT}")
    # Drop the upstream count, validation and worker/timer. Keep all the sieve logic.
    header = data.split(b"static size_t prime_sieve_count(")[0]
    for include in (b"pthread.h", b"unistd.h"):
        header = header.replace(b"#include <" + include + b">\n", b"")
    (OUT/"msubra.h").write_bytes(header)


def literal():
    data = bytearray()
    labels, jumps = {}, []
    for line in (HERE/"astra.hex").read_text().splitlines():
        code, _, comment = line.partition("#")
        if comment.strip().startswith("@"):
            labels[comment.strip().split()[0]] = len(data)
        data.extend(bytes.fromhex(code))
        if ">@" in comment:
            size = 1 if len(code.split()[-1]) == 4 else 4
            disp = int.from_bytes(data[-size:], "little", signed=True)
            jumps.append((comment.split(">")[1].split()[0], len(data) + disp))
    for label, target in jumps:
        if labels[label] != target:
            raise ValueError(f"Target {target} differs from {label} at {labels[label]}")
    residues = [1, 7, 11, 13, 17, 19, 23, 29]
    expected = bytearray(residues)
    for r in residues:
        for t in residues:
            k = (t * pow(r, -1, 30) - r) % 30
            expected.extend((k, ((r*r) % 30 + r*k) // 30))
    if data[labels["@wheel"]:] != expected:
        raise ValueError("Wheel coefficients differ from residue arithmetic")
    (OUT/"astra.bin").write_bytes(data)
    return bytes(data), labels


def run(*cmd):
    sp.run(cmd, cwd=OUT, check=True)


def read(*cmd):
    return sp.check_output(cmd, cwd=OUT, text=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    adapter()
    data, labels = literal()
    (OUT/"astra.disasm.txt").write_text(read(
        "objdump", "-D", "-b", "binary", "-m", "i386:x86-64", "-M", "intel",
        "--stop-address=" + str(labels["@wheel"]), "astra.bin"))
    run("objcopy", "-I", "binary", "-O", "elf64-x86-64", "-B", "i386:x86-64",
        "--set-section-alignment", ".data=64", "--rename-section",
        ".data=.text,alloc,load,readonly,code,contents", "--redefine-sym",
        "_binary_astra_bin_start=sieve", "astra.bin", "astra.o")
    run("gcc", "-O3", "-std=c11", "-D_GNU_SOURCE", "-Wall", "-Wextra", "-Werror",
        "-c", HERE/"race.c", "-o", "race.o")
    builds = {"astra": None, "gcc": ("upstream.c", FLAGS),
              "gcc256": ("upstream.c", FLAGS + ["-mprefer-vector-width=256",
                                                 "-fno-tree-slp-vectorize"]),
              "tuned": ("tuned.c", FLAGS)}
    manifest = {"commit": COMMIT, "sha256": SHA256,
                "compiler": read("gcc", "--version").splitlines()[0],
                "host": read("uname", "-srmo").strip(),
                "cpu": re.search(r"model name\s*: (.+)", Path("/proc/cpuinfo").read_text())[1].strip(),
                "labels": labels, "builds": {}}
    for name, spec in builds.items():
        obj = name + ".o"
        if spec:
            run("gcc", *spec[1], "-I.", "-c", HERE/spec[0], "-o", obj)
        run("gcc", "race.o", obj, "-Wl,-z,noexecstack", "-lm", "-o", name)
        run("strip", name)
        if not spec and (OUT/name).read_bytes().count(data) != 1:
            raise ValueError("Linked bytes differ")
        sizes = re.findall(r"^(\.(?:text|rodata)\S*)\s+(\d+)\s", read("size", "-A", obj), re.M)
        code = sum(int(n) for s, n in sizes if s.startswith(".text")) if spec else labels["@wheel"]
        constants = sum(int(n) for s, n in sizes) - code
        manifest["builds"][name] = dict(
            source=spec[0] if spec else "astra.hex", flags=spec[1] if spec else [],
            code=code, constants=constants, file=(OUT/name).stat().st_size,
            sha256=digest(OUT/name))
        print(name, "code", code, "data", constants, "bytes", flush=True)
    (OUT/"build.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
