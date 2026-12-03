
class ProductEntity:
    def __init__(self, product_id, product_name):
        self.product_id = product_id
        self.product_name = product_name


class SalesEntity(ProductEntity):

    def __init__(self, product_id, product_name, quantity_sold):
        super().__init__(product_id, product_name)
        self.quantity_sold = quantity_sold

    def __str__(self):
        return f"{self.product_name}: {self.quantity_sold} units sold"
