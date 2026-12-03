from replenishment import orders
from utils import show_heading


# Display all replenishment orders
@show_heading("REPLENISHMENT ORDERS")
def display_orders():

    if not orders:
        print("No replenishment orders available.")
        return

    print(
        f"{'Order ID':<12}"
        f"{'Product':<12}"
        f"{'Quantity':<12}"
        f"{'Status':<12}"
    )

    print("-" * 50)

    for order in orders:
        print(
            f"{order.order_id:<12}"
            f"{order.product.name:<12}"
            f"{order.quantity:<12}"
            f"{order.get_status():<12}"
        )


# Find an order using its ID
def find_order(order_id):
    order_id = order_id.strip().upper()

    for order in orders:
        if order.order_id == order_id:
            return order

    return None


# Approve or reject an order
@show_heading("MANAGE ORDER APPROVALS")
def manage_approvals():

    pending_orders = [
        order for order in orders
        if order.get_status() == "Pending"
    ]

    if not pending_orders:
        print("No orders waiting for approval.")
        return

    print("ORDERS WAITING FOR APPROVAL")
    print("-" * 50)

    for order in pending_orders:
        print(
            f"{order.order_id} - "
            f"{order.product.name} | "
            f"{order.quantity} units"
        )

    print("-" * 50)

    order_id = input("Enter order ID: ")
    order = find_order(order_id)

    if order is None:
        print("Order not found.")
        return

    if order.get_status() != "Pending":
        print("This order has already been reviewed.")
        return

    print("\nORDER DETAILS")
    print(f"Order ID: {order.order_id}")
    print(f"Product: {order.product.name}")
    print(f"Quantity: {order.quantity} units")
    print(f"Order value: Rs. {order.calculate_value():.2f}")
    print(f"Current status: {order.get_status()}")

    print("\n1. Approve order")
    print("2. Reject order")
    print("3. Return to main menu")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        order.approve()
        print("\nOrder approved successfully.")

    elif choice == "2":
        order.reject()
        print("\nOrder rejected successfully.")

    elif choice == "3":
        print("Returning to main menu.")
        return

    else:
        print("Invalid choice.")
        return

    print(f"Updated status: {order.get_status()}")
    
    
    
# Save replenishment orders to a text file
@show_heading("SAVE ORDER REPORT")
def save_order_report():

    if not orders:
        print("No orders available to save.")
        return

    try:
        with open("orders.txt", "w", encoding="utf-8") as file:

            file.write("REPLENISHMENT ORDER REPORT\n")
            file.write("=" * 50 + "\n\n")

            for order in orders:

                file.write(f"Order ID: {order.order_id}\n")
                file.write(f"Product: {order.product.name}\n")
                file.write(f"Quantity: {order.quantity} units\n")

                file.write(
                    f"Order value: Rs. "
                    f"{order.calculate_value():.2f}\n"
                )

                file.write(
                    f"Status: {order.get_status()}\n"
                )

                file.write("-" * 50 + "\n")

            file.write(f"\nTotal orders: {len(orders)}\n")

        print("Order report saved successfully.")
        print("File name: orders.txt")

    except OSError:
        print("Unable to save the order report.")