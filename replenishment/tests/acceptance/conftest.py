
import pytest
from sqlalchemy.engine import make_url

from app import create_app


@pytest.fixture(autouse=True)
def protect_test_database():
    app = create_app()

    database_url = make_url(
        app.config["SQLALCHEMY_DATABASE_URI"]
    )

    if database_url.database != "replenishment_schema_test":
        pytest.fail(
            "Unsafe database configuration. "
            "Acceptance tests must use "
            "replenishment_schema_test.",
            pytrace=False
        )
