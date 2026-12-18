# Huffman Compression Cost Study
## Run on your Mac
Open a terminal in this folder. The Python scripts use only the standard library. Tested on Python 3.12.

    python3 huffman.py
    python3 huffman.py datasets/telemetry.txt
    python3 tests/test_project.py
    python3 benchmark.py

The first command runs a built-in example, even when huffman.py is copied alone. For custom data put one event ID and its frequency on each line, like the sample. IDs range from 0 to 65535. Provide 1 to 4096 distinct IDs, each with a positive count up to one billion.

## Read the code in this order
1. Node stores a weight and optional children. A leaf holds the ID of one event.
2. build_heap removes the two lightest entries, joins them and pushes their parent back. With counts 60, 20, 10, 10, the parent weights are 20, 40 and 100. The unique ticket settles ties consistently. Tuple position 2 contains the tree node.
3. build_sort has the same merge rule. It sorts the list every round so the smallest entries sit at the end.
4. make_codes walks from root to leaf, adding 0 for left and 1 for right. A frequent event near the root gets a short code.
5. calculate_costs multiplies each event count by its code length. The four contributions are 60, 40, 30 and 30 bits. Four distinct IDs need two bits each with fixed length, giving 200 bits for 100 events.
6. main compares the two codebooks and checks prefix freedom. The tests also try every possible merge choice for small inputs to check optimal cost independently.

## Evidence
evidence/expected_demo.txt is the expected demo output. evidence/tests.txt records the validation run. evidence/reference contains the measured inputs, CSVs, graph and environment. Running benchmark.py creates a separate results folder. Run the tests without Python's -O flag so assertions execute.
