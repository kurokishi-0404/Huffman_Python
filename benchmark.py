"""Measure only tree construction. Each run writes to a new evidence folder."""
import csv
import platform
import random
from pathlib import Path
from statistics import median
from tempfile import mkdtemp
from time import perf_counter_ns
import tracemalloc
from huffman import build_heap, build_sort, make_codes

def main():
    base = Path(__file__).resolve().parent / "evidence"
    base.mkdir(exist_ok=True)
    folder = Path(mkdtemp(prefix="run-", dir=base))
    with (folder / "trials.csv").open("w", newline="") as raw, (folder / "summary.csv").open("w", newline="") as summary:
        trials = csv.writer(raw)
        stats = csv.writer(summary)
        trials.writerow(["k", "method", "trial", "microseconds", "status"])
        stats.writerow(["k", "method", "median_us", "peak_bytes", "merges"])
        for k in (8, 32, 128, 512, 1024, 2048):
            rng = random.Random(183 + k)
            counts = {i: rng.randint(1, 1000) for i in range(k)}
            (folder / f"k{k}.txt").write_text("".join(f"{i} {v}\n" for i, v in counts.items()))
            methods = [("heap", build_heap), ("sort", build_sort)]
            expected = make_codes(build_heap(counts))
            times = {"heap": [], "sort": []}
            for trial in range(8):
                for name, build in methods:
                    start = perf_counter_ns()
                    tree = build(counts)
                    elapsed = (perf_counter_ns() - start) / 1000
                    assert make_codes(tree) == expected
                    del tree
                    if trial:  # Discard the first (warm-up) round.
                        times[name].append(elapsed)
                        trials.writerow([k, name, trial, elapsed, "PASS"])
                methods.reverse()
            for name, build in sorted(methods):
                tracemalloc.start()
                tree = build(counts)
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                del tree
                stats.writerow([k, name, median(times[name]), peak, k - 1])
    (folder / "environment.txt").write_text(platform.python_version() + "\n" + platform.platform() + "\n" + platform.machine())
    print(folder)

if __name__ == "__main__":
    main()
