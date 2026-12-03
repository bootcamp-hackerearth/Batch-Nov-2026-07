def show_message(func):

    def wrapper():
        print("\nStarting forecast calculation...")
        func()
        print("Forecast calculation completed.")

    return wrapper