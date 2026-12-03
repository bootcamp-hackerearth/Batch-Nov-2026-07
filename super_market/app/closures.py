
def create_discount_calculator(discount_percentage):

    def calculate_discount(price):
        discount = price * discount_percentage / 100
        final_price = price - discount
        return final_price

    return calculate_discount


grocery_discount = create_discount_calculator(10)


def calculate_product_discount(price):
    return grocery_discount(price)
