This program prints an invoice for a shop order. main.py is the starting point, and it uses the other files.

main(order) takes a list of (product code, quantity) pairs. All money is in whole cents inside the program.

- Product codes ignore upper and lower case. An unknown code raises a KeyError.
- A line with 10 or more of the same product gets 10% off. The discount applies to the whole line (price times quantity), and the result is rounded down to a whole cent.
- The subtotal is the sum of the line totals after discounts.
- Tax is 8% of the subtotal, rounded down to a whole cent. The total is the subtotal plus the tax.

Keep the existing file names, function names and invoice layout.
