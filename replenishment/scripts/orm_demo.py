from app import create_app
from app.extensions import db
from app.db_models.sku import SKU

def run_demo():
    app = create_app()

    with app.app_context():

        sku_id = "ORM001"

        existing = db.session.get(SKU, sku_id)

        if existing is not None:
            print("Demo SKU already exists.")
            print("Please use another demo SKU ID.")
            return

        try:
            # CREATE
            product = SKU(
                sku_id=sku_id,
                category="Grocery",
                case_pack=10,
                moq=20,
                lead_time_days=5,
                unit_cost=45.00
            )

            db.session.add(product)
            db.session.commit()

            print("\n1. CREATE")
            print(product.to_dict())

            # READ
            product = db.session.get(SKU, sku_id)

            print("\n2. READ")
            print(product.to_dict())

            # UPDATE
            product.unit_cost = 55.00
            product.moq = 30

            db.session.commit()

            print("\n3. UPDATE")
            print(product.to_dict())

            # ROLLBACK
            product.unit_cost = 100.00
            db.session.flush()

            print("\n4. ROLLBACK")
            print("Before rollback:", product.unit_cost)

            db.session.rollback()

            print("After rollback:", product.unit_cost)

            # DELETE
            db.session.delete(product)
            db.session.commit()

            print("\n5. DELETE")
            print(db.session.get(SKU, sku_id))

            print("\nORM demonstration completed.")

        except Exception as error:
            db.session.rollback()
            print("ORM demonstration failed:", error)
            raise

if __name__ == "__main__":
    run_demo()