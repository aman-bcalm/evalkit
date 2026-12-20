"""The products the shop sells."""

PRODUCTS = {
    "PEN": {"name": "Pen", "cents": 125},
    "BOOK": {"name": "Notebook", "cents": 499},
    "CLIP": {"name": "Paper clip", "cents": 7},
}


def find_product(code):
    """Return the product with this code, ignoring upper and lower case."""
    return PRODUCTS[code.upper()]
