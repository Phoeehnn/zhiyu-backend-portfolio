"""Recalculate the headline figures from the published measurements."""
import json
from pathlib import Path
from statistics import median


def main():
    data = json.loads(Path(__file__).with_name("measurements.json").read_text(encoding="utf-8"))
    window = data["window_seconds"]
    for enabled in (False, True):
        runs = [r for r in data["home"] if r["enabled"] == enabled]
        assert len(runs) == 3
        rate = median(r["valid"] / window for r in runs)
        print(f"Home cache={enabled}: {rate:.1f} successful pages/s")
        if enabled:
            total = sum(sum(r["sources"].values()) for r in runs)
            db = sum(r["sources"]["db"] for r in runs)
            print(f"  Full-page DB reads avoided: {100 * (1 - db / total):.2f}%")
        bursts = [r for r in data["cold"] if r["enabled"] == enabled]
        assert len(bursts) == 3 and all(r["valid"] == r["requests"] == 200 for r in bursts)
        print("  Cold page, list SQL per run:", [r["list_sql"] for r in bursts])

    pages = data["following"]
    assert len(pages) == 60 and len({(p["round"], p["page"]) for p in pages}) == 60
    for row in pages:
        before, after = row["before"], row["after"]
        assert all(before[k] == after[k] for k in ("order_digest", "cursor_digest", "size", "has_more"))
        assert before["size"] == 20 and before["has_more"] == (row["page"] == 1)
    totals = [sum(sum(p[version]["sql"].values()) for p in pages) for version in ("before", "after")]
    print(f"Following feed: {len(pages)} matched pages; SQL {totals[0]} -> {totals[1]}")

    likes = data["likes"]
    for row in likes:
        assert row["requests"] == row["changed"] == row["kafka"] == row["bitmap"] == row["displayed"] == 10000
        assert row["after_mixed_bucket_fields"] == row["after_mixed_dirty"] == row["mismatches"] == 0
    events = sum(r["kafka"] for r in likes)
    flushes = sum(r["flushes"] for r in likes)
    p95 = [r["visible_p95_ms"] / 1000 for r in likes]
    print(f"Likes: {events} events / {flushes} flushes = {events / flushes:.1f}:1")
    print(f"  Visible count P95: {min(p95):.2f}-{max(p95):.2f} s")


if __name__ == "__main__":
    main()
