solution.py is a program that applies a list of changes to a shop's stock and prints a summary.

The starting stock is a dictionary that maps each item name to its "count" and its "minimum". Each change is text: "receive apples 10" adds to an item's count, and "sell apples 3" takes away from it. A change is rejected, and has no effect, if the item is unknown or if it would sell more than the count.

main(start, changes) prints a report with these parts:
- Stock: for each item in alphabetical order, its final count and how much that differs from the starting count, such as "apples: 12 (+7)", "bread: 2 (-6)" or "milk: 4 (no change)".
- Reorder: each item whose final count is below its minimum, with the number needed to get back to the minimum.
- Rejected: each rejected change, in the order given.
A part with nothing to list shows "none".

Running the program must not change the starting stock that was passed in. Keep the existing function names and the report layout.
