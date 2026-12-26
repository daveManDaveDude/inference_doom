"""Select the leaders from pinned public PrimeView sessions for all languages."""
import argparse
import hashlib
import json
import urllib.request

from prepare import ROOT

SESSIONS = (10101, 10098, 10095, 10103, 10102)
URL = "https://primes.marghidanu.com/v1/sessions/{}/results"


def per_second(r):
    # The API's pps field is per thread. The race measures whole-machine throughput.
    return r["passes"] / r["duration"]


def summarize(session, refresh):
    path = ROOT/f"results{session}.json"
    url = URL.format(session)
    if refresh or not path.exists():
        with urllib.request.urlopen(url, timeout=45) as response:
            data = response.read()
        if int(json.loads(data)["id"]) != session:
            raise ValueError("Wrong session returned")
        path.write_bytes(data)
    data = json.loads(path.read_bytes())
    results = data["results"]
    if len(results) != data["results_count"] or any(
            r["session_id"] != session or r["duration"] <= 0 or r["threads"] < 1 for r in results):
        raise ValueError(f"Incomplete session {session}")
    keys = ("implementation", "solution", "label", "threads", "passes", "duration", "faithful")
    rates = []
    for r in results:
        rates.append({k: r[k] for k in keys})
    fingerprint = hashlib.sha256(json.dumps(sorted(rates, key=lambda r: json.dumps(r, sort_keys=True)),
                                            sort_keys=True).encode()).hexdigest()
    record = dict(id=session, source=url, date=data["created_at"], cpu=data["runner"]["cpu_brand"],
                  rows=len(results), categories=len({r["implementation"] for r in results}),
                  ranking_input_sha256=fingerprint)
    for name, faithful in (("all", False), ("faithful", True)):
        for group, parallel in (("single", False), ("multi", True)):
            pool = [r for r in rates if (r["threads"] > 1) == parallel
                    and (not faithful or r["faithful"])]
            winner = max(pool, key=per_second)
            record[f"{name}_{group}"] = dict(**winner, total_per_sec=round(per_second(winner), 3))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="download even if cached")
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    records = [summarize(session, args.refresh) for session in SESSIONS]
    (ROOT/"leaders.json").write_text(json.dumps(records, indent=2)+"\n")
    for r in records:
        print(r["id"], r["cpu"], r["rows"], "entries")
        for k in ("faithful_single", "faithful_multi", "all_single", "all_multi"):
            row = r[k]
            print(f"  {k:<16} {row['total_per_sec']:15,.1f}  {row['label']}")


if __name__ == "__main__":
    main()
