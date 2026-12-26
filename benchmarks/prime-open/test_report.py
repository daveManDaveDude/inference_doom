"""Negative tests for the race ledger and a check on the public ranking metric."""
import copy
import json
from pathlib import Path
from statistics import median
import tempfile
import unittest

import leaders
import report
from race import ASTRA, RUST, rate

EXAMPLE = Path(__file__).parent/"results/windows.jsonl"


class RecordedDataTests(unittest.TestCase):
    def test_report_matches_data(self):
        linux = EXAMPLE.with_name("linux.jsonl")
        table = report.table([("Windows", EXAMPLE), ("WSL2", linux)])
        self.assertIn(table, (EXAMPLE.parents[1]/"RESULTS.md").read_text(encoding="utf-8"))
        first, second = [report.read_log(p)[0] for p in (EXAMPLE, linux)]
        self.assertEqual(first["manifest"]["race_rs"], second["manifest"]["race_rs"])
        for metadata in (first, second):
            self.assertEqual(metadata["workers"], [1, 8, 16])
            self.assertEqual((metadata["rounds"], metadata["seconds"]), (12, 5))

    def test_shortlist(self):
        records = json.loads(EXAMPLE.with_name("leaders.json").read_text())
        self.assertEqual([r["id"] for r in records], list(leaders.SESSIONS))
        self.assertEqual(sum(r["rows"] for r in records), 2462)
        for r in records:
            self.assertEqual(r["faithful_single"]["label"], "CokieMiner_rust_w30")
            for key in ("all_single", "all_multi", "faithful_single", "faithful_multi"):
                winner = r[key]
                self.assertEqual(winner["threads"] > 1, key.endswith("multi"))
                self.assertEqual(winner["faithful"], key.startswith("faithful"))
                self.assertAlmostEqual(leaders.per_second(winner), winner["total_per_sec"], delta=.00051)

    def test_worker_sweep(self):
        sweep = report.summarize(EXAMPLE.with_name("sweep.jsonl"))
        self.assertEqual(sorted(r["workers"] for r in sweep), list(range(1, 17)))
        for name in (ASTRA, RUST):
            self.assertEqual(max(sweep, key=lambda r: r["median"][name])["workers"], 8)
        for row in sweep:
            self.assertEqual((row["rounds"], row["seconds"]), (4, 2))
            self.assertEqual(row["ratio"][RUST]["wins"], 4)

    def check_qualifier(self, host, filename):
        stock = report.read_log(EXAMPLE.with_name(host+".jsonl"))[0]["manifest"]
        final = report.read_log(EXAMPLE.with_name(host+"-tuned.jsonl"))[0]["manifest"]
        trial = json.loads(EXAMPLE.with_name(filename).read_text())
        scores = {}
        for key in trial["options"]:
            rows = [r for r in trial["rows"] if r["variant"] == key]
            self.assertEqual([r["round"] for r in rows], [0, 1, 2, 3])
            for row in rows:
                self.assertIn("primes=78498,", row["validation"])
                self.assertIn("validated=yes", row["validation"])
            scores[key] = median(rate(r) for r in rows[1:])
        winner = max(scores, key=scores.get)
        self.assertEqual(winner, trial["selected"])
        self.assertEqual(trial["options"][winner], final["tuning"]["rustflags"])
        self.assertEqual(trial["sha256"]["release"], stock["sha256"][RUST])
        self.assertEqual(trial["sha256"][winner], final["sha256"][RUST])
        self.assertEqual(stock["sha256"][ASTRA], final["sha256"][ASTRA])

    def test_linux_compiler_selection(self):
        self.check_qualifier("linux", "rust-screen.json")

    def test_windows_compiler_selection(self):
        self.check_qualifier("windows", "windows-rust-screen.json")

    def test_exhibition_scores(self):
        data = json.loads(EXAMPLE.with_name("precomputed.json").read_text())
        scores = {}
        for r in data["runs"]:
            self.assertIn("faithful=no", r["result"])
            self.assertIn("78498", r["validation"])
            self.assertEqual(r["loops_per_sec"], rate(r))
            scores.setdefault(r["name"], []).append(rate(r))
        self.assertEqual([len(s) for s in scores.values()], [3, 3, 3])
        text = (EXAMPLE.parents[1]/"RESULTS.md").read_text(encoding="utf-8")
        for series in scores.values():
            self.assertIn(f"{median(series):,.0f}", text)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(map(json.loads, EXAMPLE.read_text().splitlines()))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.jsonl"

    def write(self):
        self.path.write_text("".join(json.dumps(r)+"\n" for r in self.rows))

    def check_bad(self, message):
        self.write()
        with self.assertRaisesRegex(ValueError, message):
            report.summarize(self.path)

    def test_full_duration(self):
        r = dict(result="entry;100;5.125;16;tags")
        self.assertEqual(rate(r), 100/5.125)
        self.assertEqual(leaders.per_second(dict(passes=100, duration=5.125, threads=16, pps=1)),
                         rate(r))

    def test_warmup_exclusion_and_order(self):
        expected = report.summarize(EXAMPLE)
        for row in self.rows[1:]:
            if not row["round"]:
                old = row["result"].split(";")[1]
                row["result"] = row["result"].replace(";"+old+";", ";1;")
                row["validation"] = row["validation"].replace("passes="+old+",", "passes=1,")
        self.write()
        self.assertEqual(report.summarize(self.path), expected)
        self.assertEqual(expected[0]["rounds"], 12)
        self.assertIn(RUST, expected[0]["ratio"])
        self.assertIn(ASTRA, expected[0]["median"])

    def test_duplicate(self):
        self.rows.append(copy.deepcopy(self.rows[-1]))
        self.check_bad("duplicate")

    def test_missing(self):
        self.rows.pop()
        self.check_bad("missing")

    def test_wrong_cpu(self):
        self.rows[3]["cpus"] = [5]
        self.check_bad("affinity")

    def test_wrong_count(self):
        self.rows[-1]["validation"] = self.rows[-1]["validation"].replace("78498", "78497")
        self.check_bad("invalid")

    def test_impossible_clock(self):
        self.rows[-1]["wall_s"] = 4.5
        self.check_bad("clock")

    def test_changed_binary(self):
        self.rows[0]["manifest"]["kernel"] = ""
        self.check_bad("source changed")

    def test_unbalanced_order(self):
        self.rows[3], self.rows[4] = self.rows[4], self.rows[3]
        self.check_bad("unbalanced")


if __name__ == "__main__":
    unittest.main()
