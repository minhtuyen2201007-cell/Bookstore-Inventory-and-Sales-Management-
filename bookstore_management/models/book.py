class Book:
    def __init__(
        self,
        isbn,
        title,
        author,
        publisher="",
        publish_year=None,
        category_id=None,
        category_name="",
        price=0.0,
        total_quantity=0,
        available_quantity=0,
        shelf_location="",
    ):
        self.isbn = isbn
        self.title = title
        self.author = author
        self.publisher = publisher or ""
        self.publish_year = publish_year
        self.category_id = category_id
        self.category_name = category_name or ""
        self.price = float(price or 0)
        self.total_quantity = int(total_quantity or 0)
        self.available_quantity = int(available_quantity or 0)
        self.shelf_location = shelf_location or ""

    @property
    def borrowed_quantity(self) -> int:
        return max(0, self.total_quantity - self.available_quantity)
