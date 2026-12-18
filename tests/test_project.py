"""Black-box tests of the executable, including an exhaustive optimal-cost oracle."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

@lru_cache(None)
def best(weights):
    # Try every pair of remaining subtrees, even non-greedy choices.
    if len(weights) == 1:
        return 0
    candidates = []
    for i, a in enumerate(weights):
        for j in range(i + 1, len(weights)):
            joined = a + weights[j]
            rest = [v for t, v in enumerate(weights) if t not in (i, j)]
            candidates.append(joined + best(tuple(sorted(rest + [joined]))))
    return min(candidates)

def run(text, folder):
    path = folder / "input.txt"
    path.write_text(text)
    return subprocess.run([sys.executable, str(ROOT / "huffman.py"), str(path)], capture_output=True, text=True)

def check(pairs, folder, expected=None):
    result = run("".join(f"{i} {v}\n" for i, v in pairs), folder)
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    book = {}
    for line in lines[1:len(pairs)+1]:
        symbol, freq, code, contribution = line.split()
        book[int(symbol)] = code
        assert int(contribution) == int(freq)*len(code)
    metrics = dict(line.split() for line in lines[len(pairs)+1:])
    k, n = len(pairs), sum(v for _, v in pairs)
    bits = sum(v*len(book[i]) for i, v in pairs)
    fixed = n*max(1, (k-1).bit_length())
    assert len(book) == k and int(metrics["events"]) == n
    assert int(metrics["huffman_bits"]) == bits <= fixed == int(metrics["fixed_bits"])
    assert int(metrics["huffman_bytes"]) == 12 + (18*k-1+7)//8 + (bits+7)//8
    assert int(metrics["fixed_bytes"]) == 12 + 2*k + (fixed+7)//8
    assert metrics["validation"] == "PASS"
    if k <= 7:
        optimum = n if k == 1 else best(tuple(sorted(v for _, v in pairs)))
        assert bits == optimum
    if expected is not None:
        assert bits == expected
    # Insert codes in a separate trie. Decode two visits to each symbol.
    trie = {}
    for symbol, code in book.items():
        node = trie
        for bit in code:
            assert bit in "01" and "id" not in node
            node = node.setdefault(bit, {})
        assert not node
        node["id"] = symbol
    msg = list(book) + list(reversed(book))
    encoded = "".join(book[s] for s in msg)
    node, decoded = trie, []
    for bit in encoded:
        node = node[bit]
        if "id" in node:
            decoded.append(node["id"])
            node = trie
    assert decoded == msg and node is trie
    return book

def main():
    rng = random.Random(183)
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        cases = [
            ("singleton", [7], 7), ("two maximum counts", [10**9]*2, 2*10**9),
            ("equal power of two", [5]*4, 40), ("equal non-power of two", [1]*3, 5),
            ("telemetry", [60,20,10,10], 160), ("skew", [997,1,1,1], 1005),
            ("classic six", [5,9,12,13,16,45], 224),
            ("4096 equal IDs", [1]*4096, 49152),
            ("4096 at max count", [10**9]*4096, 49152*10**9)]
        fib = [1,1]
        while fib[-1] + fib[-2] <= 10**9:
            fib.append(fib[-1]+fib[-2])
        cases.append(("Fibonacci deep tree", fib, None))
        for name, weights, expected in cases:
            book = check(list(enumerate(weights)), folder, expected)
            if name.startswith("Fibonacci"):
                assert max(map(len, book.values())) == len(fib)-1
            print(f"PASS {name} (k={len(weights)})")
        pairs = [(65535,10),(0,60),(12,10),(9,20)]
        assert check(pairs, folder, 160) == check(list(reversed(pairs)), folder, 160)
        print("PASS unordered rows, ties, IDs 0 and 65535")
        for _ in range(100):
            k = rng.randint(1,7)
            check(list(enumerate(rng.choices(range(1,13), k=k))), folder)
        print("PASS 100 seeded histograms checked against all-pairs optimum")
        bad = {"empty":"\n","zero":"1 0","negative":"1 -2","decimal":"1 2.5","duplicate":"0 1\n00 2",
               "missing count":"1","extra token":"1 2 3","ID beyond max":"65536 5",
               "negative ID":"-1 2","count beyond max":"1 1000000001","bad ID":"x 2",
               "over 4096 rows":"".join(f"{i} 1\n" for i in range(4097))}
        for name, text in bad.items():
            p = run(text, folder)
            assert p.returncode != 0 and p.stderr.strip(), name
            print("PASS rejected", name)
        print("ALL CHECKS PASSED")
if __name__ == "__main__":
    main()
