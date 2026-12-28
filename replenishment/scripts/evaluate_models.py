from pathlib import Path

from app import create_app

from app.forecasting.features import load_weekly_sales

from app.forecasting.lightgbm_model import (
    load_categories,
    load_calendar
)

from app.accuracy.evaluation import (
    evaluate_models,
    calculate_wape,
    split_history
)


def main():
    app = create_app()

    with app.app_context():
        history = load_weekly_sales()
        categories = load_categories()
        promotions, holidays = load_calendar()

        training, holdout = split_history(history)

        print("MODEL ACCURACY EVALUATION")
        print("-" * 65)

        print("Training history:", len(training))
        print("Holdout records:", len(holdout))

        print(
            "Training cutoff:",
            training["week_start"].max().date()
        )

        print(
            "Holdout start:",
            holdout["week_start"].min().date()
        )

        results, comparison = evaluate_models(
            history,
            categories,
            promotions,
            holidays
        )

        print("\nCATEGORY-WISE MODEL PERFORMANCE")

        print(
            results.round(2).to_string(index=False)
        )

        print(
            "\nEvaluated records:",
            len(comparison)
        )

        baseline_wape = calculate_wape(
            comparison["actual_units"],
            comparison["baseline_units"]
        )

        model_wape = calculate_wape(
            comparison["actual_units"],
            comparison["model_units"]
        )

        print(
            f"\nOverall baseline WAPE: {baseline_wape:.2f}%"
        )

        print(
            f"Overall LightGBM WAPE: {model_wape:.2f}%"
        )

        selected = results.set_index(
            "category"
        )["selected_model"].to_dict()

        comparison["selected_units"] = comparison.apply(
            lambda row: (
                row["model_units"]
                if selected[row["category"]] == "lightgbm"
                else row["baseline_units"]
            ),
            axis=1
        )

        selected_wape = calculate_wape(
            comparison["actual_units"],
            comparison["selected_units"]
        )

        print(
            f"Selected models WAPE: {selected_wape:.2f}%"
        )

        print("\nMODEL SELECTION SUMMARY")

        print(
            results["selected_model"].value_counts()
        )

        output = Path("data/generated")
        output.mkdir(parents=True, exist_ok=True)

        results.to_csv(
            output / "model_evaluation.csv",
            index=False
        )

        comparison.to_csv(
            output / "holdout_comparison.csv",
            index=False
        )

        print("\nEvaluation reports generated.")
        print("Model evaluation completed.")


if __name__ == "__main__":
    main()