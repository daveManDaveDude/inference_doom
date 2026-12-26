"""Build unedited CokieMiner, then link Astra into a second copy of its runner."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "primes"))
try:
    from build import COMMIT, FLAGS, OUT as ORIGINAL, SHA256, SOURCE, SRC, digest
    from fetch import main as fetch_base
finally:
    sys.path.pop(0)

ROOT = ORIGINAL.with_name("prime-open")
WIN = os.name == "nt"
OUT = ROOT / ("windows" if WIN else "linux")
SUFFIX = ".exe" if WIN else ""
TOOLS = ROOT / "tools"
RUST = "PrimeRust/solution_8"
D = "PrimeD/solution_2"
LISP = "PrimeLisp/solution_2"
CPP = "PrimeCPP/solution_3"
EXPECTED = {
    RUST: "eb0e84e554cdf88265c0ad62adec32a28cb07b122d076d3ecaabf707602cbcfe",
    LISP: "96b9cb4af75d03631cced5f094c21a7543bc53249b0dafe4d7aa3d822a2e07e5",
    D: "7bebcbc385459a5bbeb11780b8cec1ef42bb3284cde278e2ed5b3ee8ccda75d2",
    CPP: "3e2a02f0ca671fab1ca705209b94bfef27ccded6d24ce18e4fc52e454b3efc44",
}
KERNEL = "a2462ba9dd54daccf81a15c5f31e1b587104a5ace9e31095211f9ea6d0393add"


def ensure_sources():
    if not SRC.exists():
        fetch_base()
    missing = [d for d in EXPECTED if not (SRC/d).is_dir()]
    if missing:
        sp.run(["git", "sparse-checkout", "add", *missing], cwd=SRC, check=True)
    for d, expected in EXPECTED.items():
        h = hashlib.sha256()
        for f in sorted((SRC/d).rglob("*"), key=Path.as_posix):
            if f.is_file():
                h.update(f.relative_to(SRC).as_posix().encode() + b"\0")
                h.update(hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).digest())
        if h.hexdigest() != expected:
            raise ValueError(f"Expected clean {d} at {COMMIT}")
    if hashlib.sha256(SOURCE.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != SHA256:
        raise ValueError(f"Expected original C source at {COMMIT}")


def package_astra():
    data = b"".join(bytes.fromhex(line.partition("#")[0])
                    for line in (HERE.parent/"primes/astra.hex").read_text().splitlines())
    if len(data) != 1302 or hashlib.sha256(data).hexdigest() != KERNEL:
        raise ValueError("Astra bytes changed since the C and C++ race")
    (OUT/"astra.bin").write_bytes(data)
    if WIN:
        tools = Path(r"C:\Program Files\Microsoft Visual Studio")
        clang = shutil.which("clang") or next(tools.glob("*/*/VC/Tools/Llvm/x64/bin/clang.exe"))
        (OUT/"literal.S").write_text('.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "astra.bin"\n')
        sp.run([clang, "-c", "literal.S", "-o", "astra.obj"], cwd=OUT, check=True)
        return OUT/"astra.obj"
    sp.run(["objcopy", "-I", "binary", "-O", "elf64-x86-64", "-B", "i386:x86-64",
            "--set-section-alignment", ".data=64", "--rename-section",
            ".data=.text,alloc,load,readonly,code,contents", "--redefine-sym",
            "_binary_astra_bin_start=sieve", "astra.bin", "astra.o"], cwd=OUT, check=True)
    return OUT/"astra.o"


def main():
    ensure_sources()
    OUT.mkdir(exist_ok=True, parents=True)
    obj = package_astra()
    local = TOOLS / ("msvc" if WIN else "rust") / "bin"
    if (local / ("rustc"+SUFFIX)).is_file():
        os.environ["PATH"] = str(local) + os.pathsep + os.environ["PATH"]
    os.environ["CARGO_HOME"] = str(OUT/"cargo-home")
    os.environ["CARGO_TARGET_DIR"] = str(OUT/"target")
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER"):
        os.environ.pop(key, None)
    work = OUT/"rust"
    shutil.copytree(SRC/RUST, work, dirs_exist_ok=True)
    package = work/"cokieminer-sieve"
    files = package/"src"

    def cargo(*args):
        sp.run(["cargo", *args], cwd=work, check=True)

    def collect(name):
        dest = OUT/(name+SUFFIX)
        shutil.copy2(OUT/"target/release"/dest.name, dest)
        if name != "cokieminer-sieve" and dest.read_bytes().count((OUT/"astra.bin").read_bytes()) != 1:
            raise ValueError(f"Literal kernel missing from {dest.name}")

    # Compile the original workspace first, before adding any local targets.
    cargo("test", "--offline", "-p", "cokieminer-sieve")
    cargo("build", "--offline", "--release", "--bin", "cokieminer-sieve")
    collect("cokieminer-sieve")

    # Keep race.rs and cli.rs unmodified, including black_box and worker timing.
    main_rs = (files/"main.rs").read_text()
    runner = main_rs.replace("use cokieminer_sieve::{PrimeSieve, SieveSize};",
                             "mod astra;\nuse astra::PrimeSieve;\nuse cokieminer_sieve::SieveSize;")
    runner = runner.replace("fn main() -> ExitCode {", "fn main() -> ExitCode {\n    astra::check_cpu();")
    runner = runner.replace("CokieMiner_rust_w30;", "Astra_w30;")
    runner = runner.replace("config.size.bytes(),", "config.size.bytes() + 1,")
    if "use astra::PrimeSieve;" not in runner or "astra::check_cpu();" not in runner:
        raise ValueError("Unexpected upstream main.rs")
    (files/"astra_main.rs").write_text(runner)
    for name, entry in (("astra", "astra_main"), ("verify", "verify")):
        shutil.copyfile(HERE/(name+".rs"), files/(name+".rs"))
        with (package/"Cargo.toml").open("a") as f:
            f.write(f'\n[[bin]]\nname = "{name}"\npath = "src/{entry}.rs"\n')
        cargo("rustc", "--offline", "--release", "-p", "cokieminer-sieve",
              "--bin", name, "--", "-C", f"link-arg={obj}")
        collect(name)
    verified = sp.check_output([OUT/("verify"+SUFFIX)], text=True)
    print(verified.strip())
    manifest = dict(commit=COMMIT, platform=platform.platform(), kernel=KERNEL,
                    rustc=sp.check_output(["rustc", "-Vv"], text=True).strip(),
                    cargo=sp.check_output(["cargo", "-V"], text=True).strip(),
                    verified=verified.splitlines(), sha256={})
    binaries = ["cokieminer-sieve", "astra", "verify"]
    if WIN:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            manifest["cpu"] = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    else:
        manifest["cpu"] = next(line.split(":")[1].strip() for line in
                               Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))
        manifest["gcc"] = sp.check_output(["gcc", "--version"], text=True).splitlines()[0]
        sp.run(["gcc", *FLAGS, SOURCE, "-o", OUT/"msubra", "-lm", "-lpthread"], check=True)
        binaries.append("msubra")
    for name in binaries:
        manifest["sha256"][name] = digest(OUT/(name+SUFFIX))
    manifest["race_rs"] = digest(files/"race.rs")
    (OUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(f"Built and verified in {OUT}")


if __name__ == "__main__":
    main()
