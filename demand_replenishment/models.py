# Product class
class Product:

    def __init__(self, product_id, name, category,
                 price, stock, lead_time, moq, sales):

        self.product_id = product_id
        self.name = name
        self.category = category
        self.price = price
        self._stock = stock
        self.lead_time = lead_time
        self.moq = moq
        self.sales = sales

    def get_stock(self):
        return self._stock

    def update_stock(self, quantity):
        if quantity >= 0:
            self._stock = quantity
        else:
            print("Stock cannot be negative.")

    def __str__(self):
        return (
            f"{self.product_id} - {self.name} | "
            f"Stock: {self._stock} units"
        )


# Replenishment order class
class ReplenishmentOrder:

    def __init__(self, order_id, product, quantity):
        self.order_id = order_id
        self.product = product
        self.quantity = quantity
        self._status = "Pending"

    def get_status(self):
        return self._status

    def calculate_value(self):
        return self.quantity * self.product.price

    def approve(self):
        if self._status == "Pending":
            self._status = "Approved"
        else:
            print("Order has already been reviewed.")

    def reject(self):
        if self._status == "Pending":
            self._status = "Rejected"
        else:
            print("Order has already been reviewed.")

    def __str__(self):
        return (
            f"Order: {self.order_id} | "
            f"Product: {self.product.name} | "
            f"Quantity: {self.quantity} | "
            f"Status: {self._status}"
        )