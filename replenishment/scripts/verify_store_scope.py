"""Read-only verification for the populated final demo database."""
import json

from app import create_app
from app.extensions import db
from app.accuracy.storage import get_latest_completed_run
from app.forecasting.engine import artifact_directory
from lightgbm import Booster

BASE = "/api/v1"
FIELDS = ("inventory_records", "daily_sales_records", "weekly_sales_records",
          "total_units", "total_revenue", "forecast_records",
          "pending_approvals", "auto_approved")


def main():
    app = create_app()
    with app.app_context():
        if db.engine.url.database != "replenishment_sprint3_final":
            raise RuntimeError("Select replenishment_sprint3_final for verification")
        run = get_latest_completed_run()
        assert run is not None
        directory = artifact_directory(run.run_id)
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        assert len(manifest["models"]) == 8
        for item in manifest["models"]:
            booster = Booster(model_file=str(directory / item["file"]))
            assert booster.feature_name() == manifest["features"]
        print("[PASS] Eight native LightGBM models and training metadata")
        print("Run:", run.run_id)

    with app.test_client() as client:
        def get(path):
            response = client.get(BASE + path)
            assert response.status_code == 200, (path, response.get_json())
            return response.get_json()

        network = get("/dashboard")
        summaries = []
        for store in get("/stores"):
            sid = store["store_id"]
            dashboard = get(f"/dashboard?store_id={sid}")
            summaries.append(dashboard)
            assert dashboard["stores"] == 1
            assert dashboard["inventory_records"] == 40
            assert dashboard["forecast_records"] == 320
            for path in ("inventory?", "orders?", "approvals?",
                         "recommendations?status=pending&",
                         "recommendations?status=auto_approved&"):
                rows = get(f"/{path}store_id={sid}")
                assert all(row["store_id"] == sid for row in rows)
            report = get(f"/accuracy/holdout?store_id={sid}")
            assert report["selection_scope"] == "category"
            assert report["categories"]
            assert all(row["store_id"] == sid for row in report["categories"])
            print(f"[PASS] {sid} {store['region']}: 40 inventory records, 320 forecasts, filtered operations and WAPE")

        for field in FIELDS:
            assert abs(sum(row[field] for row in summaries) - network[field]) < 0.01, field

        assert client.get(BASE + "/dashboard?store_id=UNKNOWN").status_code == 404
        print("[PASS] Network totals reconcile with all stores")
        print("ALL STORE SCOPE CHECKS PASSED")


if __name__ == "__main__":
    main()
