"""Offline regression tests for the article, machine code and timer evidence."""
from hashlib import sha256
from statistics import median
import unittest
from unittest.mock import patch

import audit4
import report4 as r
import results4 as tables
from standalone4 import image


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen, cls.builds, cls.races = r.stats()
        cls.controls = tables.diagnostics(r.DATA, cls.builds)
        cls.article = (r.HERE.parents[1] / "docs/astra-prime-sieve.md").read_text(encoding="utf-8")

    def test_deadline_and_pilots(self):
        runs = [x for x in self.races[8] if x["name"] == "astra4"]
        self.assertEqual(len(runs), 12)
        self.assertEqual([x["round"] for x in runs if x["passes"]-x["workers"] > 3_000_000],
                         [2, 4, 7, 8])
        peak = max(runs, key=lambda x: x["passes"])
        self.assertEqual((peak["round"], peak["seconds"], peak["passes"]), (4, 5.0001746, 3007353))
        self.assertEqual(peak["passes"] - peak["workers"], 3007345)
        pilot = max(r.pilots(), key=lambda x: x["passes"])
        self.assertEqual((pilot["name"], pilot["passes"]), ("sm", 3043489))
        self.assertNotIn(pilot["passes"], r.values(self.races[8], "astra4"))
        self.assertEqual(median(r.values(self.races[8], "astra4")), 2994932.5)

    def test_article_and_results(self):
        table = self.article.split("| Build |", 1)[1].splitlines()[2:8]
        keys = ["astra4", "index4", "astra3", "clang3", "clang4", "size4"]
        self.assertEqual(len(table), len(keys))
        data = self.races[8]
        for key, line in zip(keys, table):
            nums = r.values(data, key)
            fields = [x.strip().strip("*") for x in line.strip("|").split("|")]
            self.assertEqual(fields[1:4], [r.fmt(median(nums)), f"{max(nums):,}",
                                           f"{median(r.series(data, key)):,.0f}"])
            if key != "astra4":
                gains = r.paired(data, "astra4", key)
                self.assertEqual(fields[4:], [f"{median(gains):+.2f}%", "12/12"])
                self.assertGreater(min(gains), 0)
        self.assertEqual(tables.render(), (r.HERE / "RESULTS.md").read_text(encoding="utf-8"))

    def test_paired_results(self):
        for n, gain, wins in [(8, 4.65, 12), (1, 3.93, 11), (16, 3.80, 4)]:
            values = r.paired(self.races[n], "astra4", "index4")
            self.assertEqual((round(median(values), 2), sum(v > 0 for v in values)), (gain, wins))
        gains = r.paired(self.races[8], "index4", "clang4")
        self.assertEqual(round(median(gains), 2), 12.83)
        self.assertGreater(min(gains), 0)
        for name, gain in [("singles", 9.13), ("multiply", 19.22), ("masked", 0.90), ("index4", 4.19)]:
            self.assertEqual(round(median(r.paired(self.controls, "astra4", name)), 2), gain)
        for key, count in [("astra4", 48519), ("index4", 50494)]:
            self.assertEqual(round(median(r.series(self.controls, key, tables.cycles))), count)

    def test_replay_accepts_new_objects_but_checks_executables(self):
        original = r.DATA / "screen.json"
        record = r.read(original)
        record["recorded"] = sha256(original.read_bytes()).hexdigest()
        del record["runs"], record["rates"]
        key = record["selected"]
        record["flags"][key]["object"] = "different timestamps"
        r.check_recorded(record)
        record["flags"][key]["sha256"] = "different program"
        with self.assertRaises(ValueError):
            r.check_recorded(record)

    def test_hand_code_and_standalone(self):
        blob, labels = r.literal()
        self.assertEqual(sha256(blob).hexdigest(), self.builds["kernels"]["astra4"])
        self.assertEqual(audit4.instructions(blob, labels), 2873)
        executable = image()
        self.assertEqual((len(executable), executable[:2], executable.count(blob)), (14336, b"MZ", 1))
        self.assertEqual(executable[512:512+len(blob)], blob)
        primes = audit4.reference(1_000_000)
        self.assertEqual((len(primes), primes[-1], sum(primes)), (78498, 999983, 37550402023))
        stats, gaps = audit4.marks(primes)
        self.assertEqual(stats["column_multiplies"], 17146)
        self.assertEqual((stats["writes"], stats["distinct"], sum(gaps.values())), (33286, 32090, 65))

    def test_clang_instructions(self):
        self.assertIn(self.builds["clang3"]["object"], (r.HERE / "METHOD.md").read_text(encoding="utf-8"))
        for key, count, target in [
            ("clang3", 31, {0x791: "vpaddd", 0x79c: "vpternlogq", 0x7f3: "vpsubd", 0x7f7: "vpminud"}),
            ("clang4", 775, {0x38cb: "imul", 0x38cf: "imul"}),
            ("index4", 631, {0x273c: "imul", 0x2740: "lea"}),
        ]:
            listing = (r.HERE / (key + ".disasm.txt")).read_text(encoding="ascii").splitlines()
            decoded, offset = {}, 0
            for line in listing:
                addr, tail = line.split(":  ")
                self.assertEqual(int(addr, 16), offset)
                decoded[offset] = tail[47:].split()[0]
                offset += len(bytes.fromhex(tail[:45]))
            self.assertEqual(offset, self.builds[key]["code"])
            self.assertEqual(list(decoded.values()).count("imul"), count)
            self.assertEqual({x: decoded[x] for x in target}, target)

    def reject_race(self, change):
        header, body = r.rows(r.DATA / "windows.jsonl")
        change(header, body)
        with patch.object(r, "rows", return_value=(header, body)):
            with self.assertRaises(ValueError):
                r.race_check(r.DATA, self.builds)

    def test_missing_run(self):
        self.reject_race(lambda h, data: data.pop(-1))

    def test_wrong_mask(self):
        self.reject_race(lambda h, data: data[12].update(cpus=list(range(8))))

    def test_changed_order(self):
        self.reject_race(lambda h, data: h["orders"]["8"][0].reverse())

    def test_short_clock(self):
        self.reject_race(lambda h, data: data[12].update(wall_s=4.5))

    def test_unvalidated_result(self):
        self.reject_race(lambda h, data: data[35].update(validation="validated=no"))

    def test_incomplete_range(self):
        for name in r.NEW:
            header, body = r.rows(r.DATA / f"limits-{name}.jsonl")
            body[-1]["runs"][0]["step"] += 1
            with patch.object(r, "rows", return_value=(header, body)):
                with self.assertRaises(ValueError):
                    r.limit_check(r.DATA, name, header["object"])

    def test_wrong_control_bitmap(self):
        header, body = r.rows(r.DATA / "diagnostics.jsonl")
        body[2]["fingerprint"] = "wrong"
        with patch.object(tables, "rows", return_value=(header, body)):
            with self.assertRaises(ValueError):
                tables.diagnostics(r.DATA, self.builds)


if __name__ == "__main__":
    unittest.main()
