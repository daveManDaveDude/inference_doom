"""Bundle and smoke-test the native executables and the portable race launcher."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from kernel4 import HERE, OUT, DIGEST, require
from standalone4 import image
from race4 import FULL

ROOT = HERE.parents[1]
KIT = ROOT / "output/astra-prime-sieve-windows.zip"


def main():
    info = json.loads((OUT / "manifest.json").read_text())
    extra = json.loads((OUT / "controls.json").read_text())
    require(info["kernels"]["astra4"] == DIGEST, "Astra 4 identity")
    hashes = {**info["sha256"], **extra["index4"]["sha256"], **extra["size4"]["sha256"]}
    content = {"astra4-sieve.exe": image()}
    for k in FULL:
        for n in (k, "verify-" + k):
            data = (OUT / (n + ".exe")).read_bytes()
            require(sha256(data).hexdigest() == hashes[n], n)
            content[n+".exe"] = data
    for f in (OUT/"manifest.json", OUT/"controls.json", HERE.parent/"prime-open/race.py",
              HERE/"race4.py", ROOT/"COPYING.md", OUT/"rust/cokieminer-sieve/LICENSE"):
        content[f.name] = f.read_bytes()
    content["race.cmd"] = (HERE/"race.cmd").read_text().replace("\n", "\r\n").encode("ascii")
    content["README.txt"] = """Astra 4 on Windows x64

These native builds target the AMD Ryzen 7 8700F on the test PC. Astra 4
uses AVX2, BMI1/2, AVX-512F/BW/VL/VBMI/VBMI2 and GFNI. The C objects use
-march=native for this CPU. Extract the whole folder before running.

For one untimed sieve in a console, run astra4-sieve.exe. It prints the
count, largest prime and sum. No Python or compiler is needed for this.

For one timed Astra 4 run, open race.cmd. Python 3.10+ is needed. It checks
the six builds, selects one processor per core, warms up for one second,
runs for five seconds and writes a dated JSONL file here.

For the complete recorded protocol, open PowerShell here and run
    python race4.py

For the six-way comparison on eight cores alone, run
    python race4.py --workers 8

All timed variants print Astra_w30 because they share a driver. The JSON
name field and the manifest hashes distinguish the executables. The
hand-written Astra 4 kernel is in astra4.exe. The closest C build is
index4.exe. Do not compare scores from simultaneous invocations.

The timing and verification programs include CokieMiner's Rust code.
See LICENSE and COPYING.md. The companion evidence kit includes the source,
measurements and build instructions under benchmarks/prime-four.
""".replace("\n", "\r\n").encode("ascii")
    KIT.parent.mkdir(exist_ok=True)
    with ZipFile(KIT, "w", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(content.items()):
            z.writestr("astra4-windows/"+name, data)
    with ZipFile(KIT) as z, TemporaryDirectory(dir=OUT) as tmp:
        require(z.testzip() is None and len(z.namelist()) == len(content), "Kit contents")
        z.extractall(tmp)
        path = Path(tmp) / "astra4-windows"
        for name, data in content.items():
            require((path/name).read_bytes() == data, name)
        if os.name == "nt":
            output = sp.check_output([path/"astra4-sieve.exe"], text=True)
            require("37550402023" in output and "999983" in output and "78498" in output, "Count")
            sp.run([sys.executable, "-B", "-c", "import race4; race4.check()"], cwd=path, check=True)
    print(KIT, KIT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
