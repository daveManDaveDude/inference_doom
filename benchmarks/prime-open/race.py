"""Balanced, sequential races. Invokes separate executables and checks every run."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import subprocess as sp
from time import perf_counter

HERE = Path(__file__).resolve().parent
WIN = os.name == "nt"
SUFFIX = ".exe" if WIN else ""
OUT = (HERE if (HERE/"manifest.json").exists() else
       HERE.parents[1]/"build/prime-open"/("windows" if WIN else "linux"))

RUST = "cokieminer-sieve"
ASTRA = "astra"
C = "msubra"
LABELS = {RUST: "CokieMiner_rust_w30", ASTRA: "Astra_w30", C: "msubra_8of30_extend"}
ORDERS = [(RUST, ASTRA), (ASTRA, RUST)] if WIN else [
    (RUST, ASTRA, C), (C, ASTRA, RUST), (ASTRA, C, RUST),
    (RUST, C, ASTRA), (C, RUST, ASTRA), (ASTRA, RUST, C),
]

if WIN:
    import ctypes as ct
    from ctypes import wintypes as wt

    win = ct.WinDLL("kernel32", use_last_error=True)
    win.GetCurrentProcess.restype = wt.HANDLE
    win.GetProcessAffinityMask.argtypes = [wt.HANDLE, ct.POINTER(ct.c_size_t), ct.POINTER(ct.c_size_t)]
    win.SetProcessAffinityMask.argtypes = [wt.HANDLE, ct.c_size_t]
    win.GetLogicalProcessorInformation.argtypes = [ct.c_void_p, ct.POINTER(wt.DWORD)]

    class CpuInfo(ct.Structure):
        _fields_ = [("mask", ct.c_size_t), ("relation", wt.DWORD), ("data", ct.c_ulonglong*2)]

    def get_cpus(proc=None):
        mask, system = ct.c_size_t(), ct.c_size_t()
        handle = win.GetCurrentProcess() if proc is None else int(proc._handle)
        if not win.GetProcessAffinityMask(handle, ct.byref(mask), ct.byref(system)):
            raise ct.WinError(ct.get_last_error())
        return unpack(mask.value)

    def set_cpus(cpus):
        if not win.SetProcessAffinityMask(win.GetCurrentProcess(), sum(1 << c for c in cpus)):
            raise ct.WinError(ct.get_last_error())

    def unpack(mask):
        return [i for i in range(mask.bit_length()) if mask & (1 << i)]

    def physical_cores():
        size = wt.DWORD()
        win.GetLogicalProcessorInformation(None, ct.byref(size))
        data = (CpuInfo * (size.value // ct.sizeof(CpuInfo)))()
        if not win.GetLogicalProcessorInformation(data, ct.byref(size)):
            raise ct.WinError(ct.get_last_error())
        return [unpack(x.mask) for x in data if x.relation == 0]
else:
    def get_cpus(proc=None):
        return sorted(os.sched_getaffinity(0 if proc is None else proc.pid))

    def set_cpus(cpus):
        os.sched_setaffinity(0, cpus)

    def physical_cores():
        groups = set()
        for cpu in get_cpus():
            f = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings")
            mask = int(f.read_text().strip().replace(",", ""), 16)
            groups.add(tuple(i for i in get_cpus() if mask & (1 << i)))
        return sorted(map(list, groups))


def launch(command, cpus):
    # The child inherits the requested affinity before any benchmark code starts.
    original = get_cpus()
    start = perf_counter()
    try:
        set_cpus(cpus)
        runner = sp.Popen(command, stdout=sp.PIPE, stderr=sp.PIPE, text=True, encoding="utf-8")
    finally:
        set_cpus(original)
    with runner:
        effective = get_cpus(runner)
        stdout, stderr = runner.communicate()
    if runner.returncode or effective != sorted(cpus):
        raise RuntimeError(f"{command}: status {runner.returncode}, mask {effective}\n{stderr}")
    return stdout.strip(), stderr.strip(), perf_counter() - start


def measure(name, cpus, seconds, directory=OUT):
    threads = len(cpus)
    command = [directory/(name+SUFFIX), "--threads", str(threads), "--seconds", str(seconds)]
    line, check, wall = launch(command, cpus)
    label, count, elapsed, workers, attrs = line.split(";")
    valid = ("Counts: 78498/78498, Valid: Pass" in check if name == C else
             "limit=1000000, primes=78498," in check and "validated=yes" in check)
    if (not valid or label != LABELS[name] or "faithful=yes" not in attrs
            or int(workers) != threads or int(count) <= 0
            or not seconds - 0.00001 <= float(elapsed) <= wall + 0.01):
        raise ValueError(f"Invalid result from {name}: {line}\n{check}, wall {wall}")
    return dict(name=name, result=line, validation=check.splitlines()[-1], wall_s=round(wall, 6))


def rate(row):
    _, n, s, *_ = row["result"].split(";")
    return int(n)/float(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rounds", type=int, default=12)
    ap.add_argument("--seconds", type=int, default=5)
    ap.add_argument("--single-cpu", type=int, default=6)
    ap.add_argument("--workers", type=int, nargs="+", help="default: 1, physical core count, logical CPU count")
    ap.add_argument("--file", type=Path, help="refuse to overwrite an existing file")
    ap.add_argument("--directory", type=Path, default=OUT, help="folder with a verified build manifest")
    ap.add_argument("--quick", action="store_true", help="Windows two-round rematch with a new log")
    args = ap.parse_args()
    if args.quick:
        if not WIN:
            ap.error("use --rounds 6 for the three-way Linux race")
        args.rounds = 2
        if not args.file:
            args.file = args.directory / datetime.now().strftime("rematch-%Y%m%d-%H%M%S.jsonl")
    if not args.file:
        args.file = args.directory / "runs.jsonl"
    if args.rounds < 1 or args.seconds < 1:
        ap.error("positive rounds and seconds required")
    cpus, cores = get_cpus(), physical_cores()
    order = [c for group in zip(*cores) for c in group]
    if sorted(order) != cpus or args.single_cpu not in cpus:
        ap.error(f"expected a uniform CPU topology and single CPU from {cpus}, got {cores}")
    sizes = args.workers or list(dict.fromkeys([1, len(cores), len(cpus)]))
    if not all(1 <= size <= len(cpus) for size in sizes):
        ap.error("invalid worker count")
    manifest = json.loads((args.directory/"manifest.json").read_text())
    for name, h in manifest["sha256"].items():
        if hashlib.sha256((args.directory/(name+SUFFIX)).read_bytes()).hexdigest() != h:
            raise ValueError(f"{name} differs from verified build")
    if args.quick:
        sp.run([args.directory/("verify"+SUFFIX)], check=True)
        print("Astra versus CokieMiner  |  Passes per second  |  Round 0 warms up each build")
    print(f"Topology: {cores}. Saving to {args.file}", flush=True)
    with args.file.open("x", encoding="utf-8") as f:
        def save(obj):
            f.write(json.dumps(obj, separators=(",", ":"))+"\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), cores=cores, workers=sizes,
                  seconds=args.seconds, rounds=args.rounds, manifest=manifest))
        for size in sizes:
            mask = [args.single_cpu] if size == 1 else sorted(order[:size])
            ratios = []
            for i in range(args.rounds+1):
                seconds = 1 if i == 0 else args.seconds
                group = ORDERS[(i-1) % len(ORDERS)]
                values = []
                rates = {}
                for name in group:
                    row = measure(name, mask, seconds, args.directory)
                    save(dict(round=i, cpus=mask, **row))
                    rates[name] = rate(row)
                    values.append(f"{name} {rate(row):,.0f}")
                if i:
                    ratios.append(rates[ASTRA]/rates[RUST])
                print(f"{size:2}T {i:2} | " + "   ".join(values), flush=True)
            print(f"{size:2}T    | Astra throughput vs Rust   {median(ratios)-1:+.2%}\n", flush=True)


if __name__ == "__main__":
    main()
