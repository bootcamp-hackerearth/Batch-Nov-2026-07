from abc import ABC, abstractmethod


class Product(ABC):

    def __init__(self, product_id, product_name, category, price):
        self.product_id = product_id
        self.product_name = product_name
        self.category = category
        self.__price = float(price)
    def __str__(self):
        return f"{self.product_name} ({self.product_id})"

    def get_price(self):
        return self.__price

    def set_price(self, new_price):
        if new_price > 0:
            self.__price = new_price
            print("Price updated successfully.")
        else:
            print("Price must be greater than zero.")

    @abstractmethod
    def display_details(self):
        pass
    


class PerishableProduct(Product):

    def __init__(self, product_id, product_name, category, price, expiry_date):
        super().__init__(product_id, product_name, category, price)
        self.expiry_date = expiry_date

    def display_details(self):
        print(
            f"ID: {self.product_id} | "
            f"Name: {self.product_name} | "
            f"Category: {self.category} | "
            f"Price: Rs.{self.get_price():.2f}"
        )
        print("Expiry Date:", self.expiry_date)


class NonPerishableProduct(Product):

    def display_details(self):
        print(
            f"ID: {self.product_id} | "
            f"Name: {self.product_name} | "
            f"Category: {self.category} | "
            f"Price: Rs.{self.get_price():.2f}"
        )
        print("Product Type: Non-Perishable")
        
class StandardProduct(Product):

    def display_details(self):
        print(
            f"ID: {self.product_id} | "
            f"Name: {self.product_name} | "
            f"Category: {self.category} | "
            f"Price: Rs.{self.get_price():.2f}"
        )