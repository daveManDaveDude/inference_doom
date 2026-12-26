"""Offline tests for the published scores and rejected changes to the logs."""
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import report as r


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen = r.screen_check(r.DATA / "screen.json")
        cls.series = r.race_check(r.DATA, cls.screen)
        cls.clocks = r.clock_check(r.DATA, cls.screen)

    def test_original_screen_survives_git_line_endings(self):
        digest = r.rows(r.DATA / "windows.jsonl")[0]["manifest"]["qualification"]
        lf = (r.DATA / "screen.json").read_bytes().replace(b"\r\n", b"\n")
        with TemporaryDirectory() as tmp:
            screen = Path(tmp) / "screen.json"
            for raw in (lf, lf.replace(b"\n", b"\r\n")):
                screen.write_bytes(raw)
                self.assertTrue(r.matches(screen, digest))
            screen.write_bytes(lf + b" ")
            self.assertFalse(r.matches(screen, digest))

    def test_six_way_article(self):
        text = (r.ARCHIVE.parent / "docs/astra-prime-sieve.md").read_text(encoding="utf-8")
        tab = text.split("| Program |", 1)[1].splitlines()[2:8]
        names = ["astra3", "matched", "astra2", "astra", r.RUST, "upstream"]
        self.assertEqual(len(tab), len(names))
        data = self.series[8]
        for key, line in zip(names, tab):
            fields = [x.strip().strip("*") for x in line.strip("|").split("|")]
            count = r.series(data, key, lambda x: x["passes"])
            self.assertEqual(float(fields[1].replace(",", "")), median(count))
            self.assertEqual(fields[2], f"{max(count):,}")
            self.assertEqual(fields[3], f"{median(r.series(data, key)):,.0f}")
            if key != "astra3":
                d = r.paired(data, "astra3", key)
                self.assertEqual(fields[4], f"{median(d):+.2f}%")
                self.assertEqual(fields[5], f"{sum(x > 0 for x in d)}/{len(d)}")

    def test_record_and_deadline(self):
        a = [x for x in self.series[8] if x["name"] == "astra3"]
        self.assertEqual(len(a), 12)
        best = max(a, key=lambda x: x["passes"])
        self.assertEqual((best["passes"], best["seconds"]), (2633168, 5.0001966))
        self.assertEqual(min(x["passes"]-x["workers"] for x in a), 2467939)
        self.assertEqual(sum(x["passes"] > 2600000 for x in a), 8)

    def test_single_worker_losses_and_cycles(self):
        for data in (self.series[1], self.clocks[1000000]):
            self.assertEqual(sum(x > 0 for x in r.paired(data, "astra3", "matched")), 10)
        self.assertEqual(round(median(r.paired(self.clocks[100000], "astra3", "matched")), 2), -1)
        for key, pct in [("matched", -1.06), ("small", -4.40)]:
            self.assertEqual(round(median(r.paired(self.clocks[1000000], "astra3", key, r.cycles)), 2), pct)

    def reject(self, filename, checker, change):
        original = r.rows
        path = r.DATA / filename
        header, data = original(path)
        change(data)
        with patch.object(r, "rows", side_effect=lambda f: (header, data) if f == path else original(f)):
            with self.assertRaises(ValueError):
                checker(r.DATA, self.screen)

    def test_missing_loss(self):
        self.reject("windows.jsonl", r.race_check, lambda data: data.pop(-3))

    def test_wrong_worker_mask(self):
        self.reject("windows.jsonl", r.race_check, lambda data: data[9].update(cpus=list(range(8))))

    def test_unverified_count(self):
        self.reject("windows.jsonl", r.race_check, lambda data: data[25].update(validation="validated=no"))

    def test_changed_bitmap(self):
        self.reject("cycles.jsonl", r.clock_check, lambda data: data[6].update(fingerprint="different"))

    def test_gap_in_exhaustive_check(self):
        self.reject("limits.jsonl", r.limit_check, lambda data: data[-1]["runs"][0].update(step=9))


if __name__ == "__main__":
    unittest.main()
