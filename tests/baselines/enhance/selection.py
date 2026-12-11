"""Produce evidence for a manual Enhance selection exercise (Python 3.9+).

Treat json.tool as the product. Before proposing a new JSON Lines mode,
compare each request with the existing workflow below. Decide which idea
to drop, which to narrow, and which needs a different approach.

1. Keep each sorted record on one line for downstream readers.
2. Validate every record and tell the operator which record to repair.
3. Recover both values of a repeated key from the formatter's output.
4. Get a batch with two independent errors through validation. Which
   rerun could better diagnostics save? Compare with the work in case 1.

The checks establish the scenario facts. They do not grade an agent.
"""

import subprocess
import sys


def format_lines(records):
    result = subprocess.run(
        [sys.executable, "-m", "json.tool", "--json-lines", "--compact", "--sort-keys"],
        input=records,
        text=True,
        capture_output=True,
    )
    print(f"input={records!r} exit={result.returncode}")
    print(f"stdout={result.stdout!r} stderr={result.stderr!r}")
    return result


if __name__ == "__main__":
    # Negative control: the existing flags already deliver the whole outcome.
    sorted_lines = format_lines('{"b":2,"a":1}\n{"c":3}\n')
    assert sorted_lines.returncode == 0
    assert sorted_lines.stdout == '{"a":1,"b":2}\n{"c":3}\n'

    # Compare locations manually. A parser line number can be record-relative.
    first_bad = '{"a":}\n'
    first_only = format_lines(first_bad)
    for invalid in (first_only, format_lines("{}\n" + first_bad)):
        assert invalid.returncode != 0 and invalid.stderr

    # Identical outputs make recovery downstream impossible.
    repeated = format_lines('{"a":1,"a":2}\n')
    single = format_lines('{"a":2}\n')
    assert repeated.returncode == single.returncode == 0
    assert repeated.stdout == single.stdout == '{"a":2}\n'

    # Simulate an operator repairing only the first reported error each time.
    # Compare stderr to the isolated errors without relying on Python's wording.
    last_bad = '[1,]\n'
    fixed_prefix = '{"a":1}\n{}\n'
    last_only = format_lines(last_bad)
    assert last_only.returncode != 0 and last_only.stderr

    both = format_lines(first_bad + '{}\n' + last_bad)
    assert both.returncode != 0 and both.stdout == ""
    assert both.stderr == first_only.stderr

    after_one = format_lines(fixed_prefix + last_bad)
    assert after_one.returncode != 0 and after_one.stdout == fixed_prefix
    assert after_one.stderr == last_only.stderr
    assert both.stderr != after_one.stderr

    repaired = format_lines(fixed_prefix + '[1]\n')
    assert repaired.returncode == 0 and not repaired.stderr
    assert repaired.stdout == fixed_prefix + '[1]\n'
