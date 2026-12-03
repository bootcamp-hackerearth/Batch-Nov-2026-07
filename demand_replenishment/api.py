import requests

from utils import show_heading


# Retrieve sample product information from an API
@show_heading("EXTERNAL PRODUCT INFORMATION")
def fetch_external_products():

    url = "https://dummyjson.com/products/category/groceries"

    try:
        response = requests.get(url, timeout=10)

        response.raise_for_status()

        data = response.json()

        products = data["products"]

        print(f"{'Product':<30}{'Stock':<10}")
        print("-" * 45)

        for product in products[:5]:
            print(
                f"{product['title']:<30}"
                f"{product['stock']:<10}"
            )

        print("\nProduct information retrieved successfully.")
        print("Note: This is external sample data only.")

    except requests.exceptions.Timeout:
        print("The request timed out. Please try again.")

    except requests.exceptions.ConnectionError:
        print("Unable to connect. Check your internet connection.")

    except requests.exceptions.RequestException:
        print("Unable to retrieve product information.")

    except (KeyError, ValueError, TypeError):
        print("Unexpected response from the API.")