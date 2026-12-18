"""Run python3 huffman.py for the four-event classroom example."""
import argparse
import heapq
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class Node:
    weight: int
    symbol: Optional[int] = None
    left: Optional["Node"] = None
    right: Optional["Node"] = None


def starting_nodes(frequencies):
    # A unique ticket breaks weight ties. Leaves get tickets in symbol order.
    entries = []
    for ticket, symbol in enumerate(sorted(frequencies)):
        weight = frequencies[symbol]
        entries.append((weight, ticket, Node(weight, symbol)))
    return entries


def build_heap(frequencies):
    queue = starting_nodes(frequencies)
    heapq.heapify(queue)
    ticket = len(queue)
    while len(queue) > 1:
        left = heapq.heappop(queue)[2]
        right = heapq.heappop(queue)[2]
        parent = Node(left.weight + right.weight, left=left, right=right)
        heapq.heappush(queue, (parent.weight, ticket, parent))
        ticket += 1
    return queue[0][2]


def build_sort(frequencies):
    nodes = starting_nodes(frequencies)
    ticket = len(nodes)
    while len(nodes) > 1:
        nodes.sort(reverse=True)  # The two smallest entries are at the end.
        left = nodes.pop()[2]
        right = nodes.pop()[2]
        parent = Node(left.weight + right.weight, left=left, right=right)
        nodes.append((parent.weight, ticket, parent))
        ticket += 1
    return nodes[0][2]


def make_codes(root):
    codes = {}

    def visit(node, path):
        if node.symbol is not None:
            codes[node.symbol] = path or "0"  # One symbol still gets one bit.
            return
        visit(node.left, path + "0")
        visit(node.right, path + "1")

    visit(root, "")
    return codes


def byte_count(bits):
    return (bits + 7) // 8  # Round up for a partially filled final byte.


def calculate_costs(frequencies, codes):
    events = sum(frequencies.values())
    k = len(frequencies)
    huffman_bits = sum(count * len(codes[symbol]) for symbol, count in frequencies.items())
    width = max(1, (k - 1).bit_length())
    fixed_bits = events * width
    # Both headers store k and the event count. Each tree node needs a marker.
    tree_bits = (2 * k - 1) + 16 * k
    return {
        "events": events, "fixed_width": width,
        "huffman_bits": huffman_bits, "fixed_bits": fixed_bits,
        "huffman_bytes": 12 + byte_count(tree_bits) + byte_count(huffman_bits),
        "fixed_bytes": 12 + 2 * k + byte_count(fixed_bits),
    }


def read_counts(path):
    counts = {}
    with path.open() as stream:
        for number, line in enumerate(stream, 1):
            fields = line.split()
            if not fields:
                continue
            if len(fields) != 2 or not all(s.isascii() and s.isdecimal() for s in fields):
                raise ValueError(f"Line {number}: expected two unsigned integers")
            symbol, count = map(int, fields)
            if not 0 <= symbol <= 65535 or not 1 <= count <= 10**9:
                raise ValueError(f"Line {number}: ID or frequency outside allowed range")
            if symbol in counts:
                raise ValueError(f"Line {number}: duplicate symbol {symbol}")
            counts[symbol] = count
            if len(counts) > 4096:
                raise ValueError("At most 4096 distinct symbols are supported")
    if not counts:
        raise ValueError("Please supply at least one symbol")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="one ID and count per line")
    args = parser.parse_args()
    try:
        counts = read_counts(args.file) if args.file else {0: 60, 1: 20, 2: 10, 3: 10}
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    codes = make_codes(build_heap(counts))
    if codes != make_codes(build_sort(counts)):
        raise RuntimeError("The two methods disagree")
    ordered = sorted(codes.values())
    for first, second in zip(ordered, ordered[1:]):
        if second.startswith(first):
            raise RuntimeError("Codebook failed the prefix check")
    print("id frequency code bits_contributed")
    for symbol in sorted(counts):
        print(symbol, counts[symbol], codes[symbol], counts[symbol] * len(codes[symbol]))
    costs = calculate_costs(counts, codes)
    for name, value in costs.items():
        print(name, value)
    print("average_bits", round(costs["huffman_bits"] / costs["events"], 4))
    print("fixed_over_huffman_payload", round(costs["fixed_bits"] / costs["huffman_bits"], 4))
    print("fixed_over_huffman_archive", round(costs["fixed_bytes"] / costs["huffman_bytes"], 4))
    print("validation PASS")


if __name__ == "__main__":
    main()
