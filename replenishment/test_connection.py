from app import create_app
from app.extensions import db
from app.models import SKU
from dotenv import load_dotenv

load_dotenv()
app = create_app()

with app.app_context():
    try:
        db.session.execute(db.text("SELECT 1"))
        print("MySQL connection successful!")

        sku_count = db.session.query(SKU).count()
        print("SKU table connection successful!")
        print("Number of SKU records:", sku_count)

    except Exception as error:
        print("Database connection failed:", error)