# Usage

    python3 -m seating pick --plan plan.csv --party 3

prints the best seats that are still free, all next to each other:

    C: 4 5 6

If no row has room, it prints `no 3 seats together` and exits 1.

The plan is a CSV file with the columns `row`, `number` and `taken` (`yes` or `no`).
