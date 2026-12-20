solution.py is a program that prints an expense report.

main(lines) takes a list of text lines. Each expense line looks like "2026-01-05, travel, Train ticket, 42.50": a date, a category, a description and an amount. Blank lines and lines starting with # are skipped. Categories ignore upper and lower case.

Amounts always have two decimal places. A negative amount, such as -12.05 or -0.50, is a refund and reduces the totals. Inside the program, amounts are whole numbers of cents, so 42.50 is 4250 and -12.05 is -1205.

The report shows the total for each category, largest first (categories with equal totals are in alphabetical order), then the overall total, then the number of refunds. Negative totals are printed like -$3.25.

Keep the existing function names and the report layout.
