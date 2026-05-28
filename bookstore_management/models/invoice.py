class Invoice:
    def __init__(self, invoice_id, invoice_date, total_amount, user_id):
        self.invoice_id = invoice_id
        self.invoice_date = invoice_date
        self.total_amount = total_amount
        self.user_id = user_id

class InvoiceDetail:
    def __init__(self, detail_id, invoice_id, isbn, quantity, price):
        self.detail_id = detail_id
        self.invoice_id = invoice_id
        self.isbn = isbn
        self.quantity = quantity
        self.price = price
