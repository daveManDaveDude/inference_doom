"""Build native Windows x64 controls with Visual Studio's LLVM tools."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess as sp
import sys
import winreg

from build import COMMIT, HERE, OUT, SHA256, adapter, digest, literal

WIN = OUT/"windows"


def main():
    WIN.mkdir(parents=True, exist_ok=True)
    clang = shutil.which("clang") or next(
        Path(r"C:\Program Files\Microsoft Visual Studio").glob(
            "*/*/VC/Tools/Llvm/x64/bin/clang.exe"))
    tools = Path(clang).parent
    adapter()
    data, labels = literal()
    os.chdir(WIN)

    def cc(*args):
        sp.run([clang, *args], check=True)

    def read(tool, *args):
        return sp.check_output([tools/(tool + ".exe"), *args], text=True)

    flags = ["-std=c11", "-O3", "-march=native", "-ffast-math"]
    cc("-O3", "-std=c11", "-mxsave", "-Wall", "-Wextra", "-Werror", "-c",
       HERE/"race.c", "-o", "race.obj")
    # Package literal bytes as a COFF .text section. No instruction mnemonics.
    Path("literal.S").write_text('.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "../astra.bin"\n')
    cc("-c", "literal.S", "-o", "astra.obj")
    builds = {"astra": None, "clang": ("upstream.c", flags),
              "clang256": ("upstream.c", flags + ["-mprefer-vector-width=256"]),
              "tuned": ("tuned.c", flags)}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        model = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    manifest = {"commit": COMMIT, "sha256": SHA256,
                "compiler": read("clang", "--version").splitlines()[0],
                "host": f"Windows build {sys.getwindowsversion().build}",
                "cpu": model, "labels": labels, "builds": {}}
    for name, spec in builds.items():
        obj, exe = name + ".obj", Path(name + ".exe")
        if spec:
            cc(*spec[1], "-I..", "-c", HERE/spec[0], "-o", obj)
        cc("-fuse-ld=lld", "race.obj", obj, "-Xlinker", "/Brepro", "-o", exe)
        if not spec and exe.read_bytes().count(data) != 1:
            raise ValueError("Linked bytes differ")
        sizes = re.findall(r"^\s*\d+\s+(\.text|\.rdata)\s+([0-9a-f]+)",
                           read("llvm-objdump", "-h", obj), re.M)
        code = sum(int(n, 16) for s, n in sizes if s == ".text") if spec else labels["@wheel"]
        constants = sum(int(n, 16) for _, n in sizes) - code
        manifest["builds"][name] = dict(
            source=spec[0] if spec else "astra.hex", flags=spec[1] if spec else [],
            code=code, constants=constants, file=exe.stat().st_size, sha256=digest(exe))
        print(name, "code", code, "data", constants, "bytes")
    Path("build.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
