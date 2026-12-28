from app import create_app

from app.replenish.generator import (
    generate_recommendations
)


def main():
    app = create_app()

    with app.app_context():
        print("=" * 55)
        print("REPLENISHMENT RECOMMENDATION ENGINE")
        print("=" * 55)

        result = generate_recommendations()

        print(
            "Inventory records:",
            result["inventory_records"]
        )

        print(
            "Recommendations created:",
            result["created"]
        )

        print(
            "No replenishment required:",
            result["not_required"]
        )

        print(
            "Skipped records:",
            result["skipped"]
        )

        print(
            "Pending approval:",
            result["pending"]
        )

        print(
            "Automatically approved:",
            result["auto_approved"]
        )

        print("=" * 55)


if __name__ == "__main__":
    main()