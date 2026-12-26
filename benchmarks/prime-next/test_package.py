"""Exercise both kits from clean extractions with spaces in their paths."""
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import unittest
from zipfile import ZipFile

from kernel import ROOT
from report import race
from standalone import image


class SourceKit(unittest.TestCase):
    def test_extracted(self):
        with tempfile.TemporaryDirectory(dir=ROOT, prefix="source test ") as tmp:
            folder = Path(tmp)
            with ZipFile(ROOT/"prime-next-source.zip") as archive:
                self.assertIsNone(archive.testzip())
                for item in archive.namelist():
                    self.assertTrue((folder/item).resolve().is_relative_to(folder.resolve()))
                archive.extractall(folder)
            project = folder/"benchmarks/prime-next"
            for script in (["report.py"], ["test_report.py"], ["audit.py", "--standalone"]):
                command = [sys.executable, project/script[0], *script[1:]]
                run = sp.run(command, cwd=folder, text=True, capture_output=True, timeout=60)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual((folder/"build/prime-next/windows/astra2-sieve.exe").read_bytes(), image())


@unittest.skipUnless(os.name == "nt", "Windows package")
class RematchKit(unittest.TestCase):
    def test_extracted(self):
        with tempfile.TemporaryDirectory(dir=ROOT, prefix="kit test ") as tmp:
            folder = Path(tmp)
            with ZipFile(ROOT/"prime-next-windows.zip") as archive:
                self.assertIsNone(archive.testzip())
                self.assertTrue(all(Path(name).name == name for name in archive.namelist()))
                archive.extractall(folder)
            program = folder/"astra2-sieve.exe"
            self.assertEqual(program.read_bytes(), image())
            printed = sp.check_output([program], text=True, cwd=folder)
            self.assertEqual(list(map(int, re.findall(r"\d+", printed))),
                             [1_000_000, 78_498, 999_983, 37_550_402_023])
            test = sp.run([os.environ["COMSPEC"], "/d", "/c", "race.cmd", "--workers", "1",
                           "--seconds", "1"], input="\r\n", capture_output=True, text=True,
                          cwd=folder, timeout=60)
            self.assertEqual(test.returncode, 0, test.stdout+test.stderr)
            log, = folder.glob("rematch-*.jsonl")
            header, runs = race(log)
            self.assertEqual((header["rounds"], len(runs[1])), (2, 2))


if __name__ == "__main__":
    unittest.main()
