from pathlib import Path

from app import create_app
from app.extensions import db


TEST_DATABASE = "replenishment_sprint2_postman"


def load_seed_statements():

    seed_file = (
        Path(__file__).resolve().parents[1]
        / "sql"
        / "demo_seed.sql"
    )

    sql = seed_file.read_text(encoding="utf-8-sig")

    sql = "\n".join(
        line for line in sql.splitlines()
        if not line.lstrip().startswith("--")
    )

    statements = []

    for statement in sql.split(";"):

        statement = statement.strip()

        if not statement:
            continue

        if statement.upper() in (
            "USE REPLENISHMENT_SPRINT2_DEMO",
            "START TRANSACTION",
            "COMMIT"
        ):
            continue

        if not statement.upper().startswith(
            ("INSERT INTO ", "SET @DEMO_RUN_ID")
        ):
            raise ValueError(
                "Unexpected statement in demo seed file"
            )

        statements.append(statement)

    return statements


def reset_postman_data():

    app = create_app()

    with app.app_context():

        url = db.engine.url

        if (
            url.get_backend_name() != "mysql"
            or url.database != TEST_DATABASE
            or url.host not in (
                "localhost",
                "127.0.0.1",
                "::1"
            )
        ):
            raise RuntimeError(
                "Reset cancelled: incorrect database"
            )

        statements = load_seed_statements()

        tables = [
            "approval",
            "forecast",
            "replenishment_rec",
            "sales_weekly",
            "forecast_run",
            "sku",
            "store"
        ]

        with db.engine.begin() as connection:

            database = connection.exec_driver_sql(
                "SELECT DATABASE()"
            ).scalar()

            if database != TEST_DATABASE:
                raise RuntimeError(
                    "Reset cancelled: incorrect database"
                )

            print("Database:", database)
            print("Clearing previous test records...")

            for table in tables:

                connection.exec_driver_sql(
                    f"DELETE FROM `{table}`"
                )

            print("Loading demonstration data...")

            for statement in statements:

                connection.exec_driver_sql(statement)

        print("Postman test data reset successfully.")
        print("Database is ready for collection execution.")


if __name__ == "__main__":
    reset_postman_data()