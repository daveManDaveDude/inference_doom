"""Regression checks for the archived data and the benchmark validator."""
import json
from pathlib import Path
import tempfile
import unittest

import report


class Evidence(unittest.TestCase):
    def test_schedules(self):
        for platform in ("windows", "linux"):
            info, groups = report.race(report.RESULTS/(platform+".jsonl"))
            report.preserved(info, platform)
            self.assertEqual({k: len(v) for k, v in groups.items()}, {1: 12, 8: 12, 16: 12})
            self.assertEqual(info["seconds"], 5)

    def test_controls(self):
        groups = report.stages(report.RESULTS/"stages.jsonl")
        self.assertEqual(len(groups), 12)

    def test_worker_sweep(self):
        samples = report.sweep(report.RESULTS/"sweep.jsonl")
        self.assertEqual(list(samples), list(range(1, 17)))

    def test_other_limits(self):
        samples = report.other_limits(report.RESULTS/"sizes.jsonl")
        self.assertEqual(list(samples), [100_000, 10_000_000])

    def test_exhaustive_coverage(self):
        path = report.RESULTS/"limits.jsonl"
        self.assertEqual(report.coverage(path), 9_999_996)
        lines = path.read_text().splitlines()
        segment = json.loads(lines[-1])
        segment["runs"][1] = segment["runs"][0]
        lines[-1] = json.dumps(segment)
        with tempfile.TemporaryDirectory() as folder:
            test = Path(folder)/"gap.jsonl"
            test.write_text("\n".join(lines))
            with self.assertRaises(ValueError):
                report.coverage(test)

    def test_invalid_logs(self):
        original = (report.RESULTS/"windows.jsonl").read_text().splitlines()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"changed.jsonl"
            for change in ("remove", "repeat", "order", "affinity", "invalid", "seconds", "label"):
                with self.subTest(change=change):
                    rows = original.copy()
                    if change == "remove":
                        rows.pop()
                    elif change == "repeat":
                        rows.append(rows[-1])
                    elif change == "order":
                        rows[4], rows[5] = rows[5], rows[4]
                    else:
                        row = json.loads(rows[4])
                        if change == "affinity":
                            row["cpus"] = [0]
                        elif change == "invalid":
                            row["validation"] = row["validation"].replace("yes", "no")
                        elif change == "label":
                            row["result"] = "Other;"+row["result"].split(";", 1)[1]
                        else:
                            fields = row["result"].split(";")
                            fields[2] = "1.0"
                            row["result"] = ";".join(fields)
                        rows[4] = json.dumps(row)
                    path.write_text("\n".join(rows))
                    with self.assertRaises(ValueError):
                        report.race(path)

    def test_warmups_do_not_score(self):
        meta, groups = report.race(report.RESULTS/"windows.jsonl")
        self.assertTrue(all(row["round"] > 0 for runs in groups.values() for group in runs
                            for row in group.values()))
        self.assertEqual(len(groups[8]), meta["rounds"])

    def test_paired_estimator(self):
        rows = [{k: {"result": f"label;{v};1"} for k, v in zip(("astra", "astra2"), both)}
                for both in [(1, 4), (10, 20), (100, 1)]]
        stats = report.summary(rows)
        self.assertEqual(stats["astra"]["lead"], 1)
        self.assertEqual(stats["astra"]["wins"], 2)
        self.assertEqual(stats["astra2"]["median"], 4)


if __name__ == "__main__":
    unittest.main()
