"""Build a source-only evidence kit with the illustrated report and verify the extracted copy."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
import pypdf
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "benchmarks/prime-comparison"
OUT = ROOT / "output/astra-prime-sieve-evidence.zip"
PDF = ROOT / "output/pdf/astra-prime-sieve.pdf"
ARTICLE = ROOT / "docs/astra-prime-sieve.md"
sys.path.insert(0, str(DIRECTORY))
import report
import report4


FOLDERS = ("primes", "prime-open", "prime-next", "prime-record", "prime-comparison", "prime-four")


def check_links(base):
    papers = [base / "docs/astra-prime-sieve.md"]
    for name in FOLDERS:
        papers.extend((base / "benchmarks" / name).glob("*.md"))
    for f in papers:
        txt = f.read_text(encoding="utf-8")
        assert "@@" not in txt
        for href in re.findall(r"\]\(([^\)]+)\)", txt):
            if href.startswith("https://"):
                continue
            path, _, id_ = href.partition("#")
            destination = (f.parent / path).resolve() if path else f.resolve()
            assert destination.is_relative_to(base.resolve()) and destination.exists(), (f, href)
            if id_:
                headings = re.findall("^#+ (.+)$", destination.read_text(encoding="utf-8"), re.M)
                assert id_ in [re.sub(r"[^\w -]", "", x.lower()).replace(" ", "-") for x in headings], href


def check_pdf():
    reader = pypdf.PdfReader(str(PDF), strict=True)
    assert len(reader.pages) == len(reader.outline) == 15
    links = []
    texts = []
    for page in reader.pages:
        body = page.extract_text()
        assert all(x not in body for x in ["@@","\ufffd","\x00","\u2011","TODO","None"])
        assert "ASTRA" in body and "RYZEN 7 8700F" in body
        texts.append(body)
        for ann in page.get("/Annots", []):
            url = ann.get_object()["/A"]["/URI"]
            assert url.startswith("https://")
            links.append(url)
        assert all("/FontFile2" in font.get_object()["/FontDescriptor"].get_object()
                   for font in page["/Resources"]["/Font"].get_object().values())
    assert len(links) == 5, links
    with pdfplumber.open(PDF) as doc:
        for p in doc.pages:
            assert p.chars and min(x["x0"] for x in p.chars) >= 39
            assert max(x["x1"] for x in p.chars) <= p.width-39
            assert min(x["top"] for x in p.chars)>20 and max(x["bottom"] for x in p.chars) <= p.height-20
            assert len(p.extract_text()) > 700
    s = report.screen_check(report.DATA/"screen.json")
    eight = report.race_check(report.DATA, s)[8]
    new = report4.stats()[2][8]
    for data, page in [(eight, 13), (new, 14)]:
        assert len(data) == 72
        for x in data:
            assert f"{x['passes']:,}" in texts[page]
    expected = {
        0: ["3,007,353", "3,007,345", "3,043,489", "2,994,932.5", "+4.65%", "15.01%"],
        5: ["2,633,168", "82.47%", "1.73%", "55.5%"],
        6: ["4,814", "2,607", "17.8%", "56,809", "57,452"],
        7: ["-1.00%", "+1.12%", "+0.24%"],
        8: ["17,146", "33,153", "VPADDW", "VPSUBW", "VPMINUW"],
        9: ["12.83%", "2,851,860", "+18.34%", "+4.65%", "(size_t)gap*c"],
        10: ["12,065", "30,313", "7,028", "33,984", "48,519", "50,494", "+9.13%"],
        11: ["Astra 4", "9,999,996", "3.7%", "9.8%"],
        13: ["2,608,821.5", "2,567,914", "+131.76%"],
        14: ["598,965", "570,352", "+3.93%", "+4.65%", "+3.80%"],
    }
    for page, needles in expected.items():
        missing = [v for v in needles if v not in texts[page]]
        assert not missing, (page+1, missing)
    print("Verified 15 pages, 15 bookmarks, 5 web links, embedded fonts, page bounds and 144 scores.")


def archive():
    allowed = {".c", ".cmd", ".csv", ".h", ".hex", ".json", ".jsonl", ".md", ".ps1", ".py", ".rs", ".txt"}
    content = {}
    for name in FOLDERS:
        for f in sorted((ROOT / "benchmarks" / name).rglob("*")):
            if f.is_file() and f.suffix.lower() in allowed and "__pycache__" not in f.parts:
                content[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    for f in [ARTICLE, PDF, ROOT/"COPYING.md", ROOT/"NOTICE.md", ROOT/"docs/chocolate-e1.md",
              ROOT/"benchmarks/pickup/RESULTS.md", ROOT/"benchmarks/pickup-fast/FOLLOWUP.md"]:
        content[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    content["README.txt"] = """ASTRA  /  THREE MILLION PRIME SIEVES IN FIVE SECONDS
AMD Ryzen 7 8700F  /  26 December 2026

Open output/pdf/astra-prime-sieve.pdf for the illustrated report.
Open docs/astra-prime-sieve.md for the editable article.
Start at benchmarks/prime-four/RESULTS.md for the six-way race.
Read benchmarks/prime-four/METHOD.md for the disassembly and calculations.

Extract the whole folder before following links or running the checks.
Run these commands from the folder containing this file, with Python 3.10 or later.

    python benchmarks/primes/report.py
    python benchmarks/prime-open/report.py
    python benchmarks/prime-open/report.py benchmarks/prime-open/results/windows-tuned.jsonl benchmarks/prime-open/results/linux-tuned.jsonl
    python benchmarks/prime-open/test_report.py
    python benchmarks/prime-next/report.py
    python benchmarks/prime-next/test_report.py
    python benchmarks/prime-record/report.py
    python benchmarks/prime-comparison/report.py --check
    python benchmarks/prime-comparison/test_report.py
    python benchmarks/prime-four/audit4.py
    python benchmarks/prime-four/report4.py
    python benchmarks/prime-four/results4.py
    python benchmarks/prime-four/test_four.py

The six prime benchmark directories include the local source and measurements.
The recorded results and the commands above work offline. Building the timed
programs again requires the pinned upstream checkout and the toolchains described
in benchmarks/prime-four/README.md. No executable or game data is included.

The three DOOM reports are here for context. Their additional links to game
code, recordings and separate test kits refer to the full Inference DOOM project.
Our source is covered by COPYING.md. See NOTICE.md and
benchmarks/prime-four/CokieMiner-LICENSE.txt.
SHA256SUMS lists checksums of all files in this archive except the list itself.
""".encode()
    content["SHA256SUMS"] = "".join(hashlib.sha256(b).hexdigest()+"  "+n+"\n" for n,b in sorted(content.items())).encode()
    work = ROOT / "build/prime-four"
    work.mkdir(parents=True, exist_ok=True)
    with ZipFile(OUT, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name,data in sorted(content.items()):
            archive.writestr("astra-prime-sieve/"+name, data)
    with ZipFile(OUT) as zf, tempfile.TemporaryDirectory(dir=work) as tmp:
        assert not zf.testzip() and len(zf.namelist()) == len(content)
        for name in zf.namelist():
            assert (Path(tmp)/name).resolve().is_relative_to(Path(tmp).resolve())
        zf.extractall(tmp)
        dest = Path(tmp) / "astra-prime-sieve"
        for f, data in content.items():
            assert (dest/f).read_bytes() == data
        check_links(dest)
        for line in content["README.txt"].decode().splitlines():
            if not line.startswith("    python "):
                continue
            args = line.split()[1:]
            q = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], capture_output=True, cwd=dest)
            if q.returncode:
                raise RuntimeError(q.stderr.decode()[-700:])
            print("Passed", *args)
    print(OUT.name, len(content), "files", OUT.stat().st_size, "bytes")

if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run the archive checks without Python's -O flag.")
    check_links(ROOT)
    check_pdf()
    archive()
