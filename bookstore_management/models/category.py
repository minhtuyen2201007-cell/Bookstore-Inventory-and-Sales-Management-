class Category:
    def __init__(self, category_id, name, description="", book_count=0):
        self.category_id = category_id
        self.name = name
        self.description = description or ""
        self.book_count = int(book_count or 0)
