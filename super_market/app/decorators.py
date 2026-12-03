
import logging

logging.basicConfig(
    filename="reports/project.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def log_function(func):
    def wrapper(*args, **kwargs):
        print("Function started:", func.__name__)
        logging.info("Function started: %s", func.__name__)

        result = func(*args, **kwargs)

        print("Function completed:", func.__name__)
        logging.info("Function completed: %s", func.__name__)

        return result

    return wrapper


@log_function
def show_forecast(product_name, demand):
    print(f"{product_name} predicted demand: {demand}")
