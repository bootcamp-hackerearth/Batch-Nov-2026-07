from app import create_app
from app.forecasting.features import (
    load_weekly_sales,
    prepare_training_data,
    FEATURE_COLUMNS
)


def main():
    app = create_app()

    with app.app_context():
        sales = load_weekly_sales()
        features = prepare_training_data(sales)

        print("FEATURE ENGINEERING")
        print("-" * 50)

        print(f"Weekly sales records: {len(sales):,}")
        print(f"Usable feature records: {len(features):,}")

        print(
            "SKU-store combinations:",
            features.groupby(["sku_id", "store_id"]).ngroups
        )

        print(
            "Missing feature values:",
            features[FEATURE_COLUMNS].isna().sum().sum()
        )

        sample = features[
            (features["sku_id"] == "P001")
            & (features["store_id"] == "S001")
        ]

        columns = [
            "sku_id", "store_id", "week_start", "units"
        ] + FEATURE_COLUMNS

        print("\nSample feature records:")
        print(sample[columns].tail(5).to_string(index=False))

        print("\nFeature engineering completed.")


if __name__ == "__main__":
    main()