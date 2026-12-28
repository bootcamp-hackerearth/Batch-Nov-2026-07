import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUTPUT = Path("data/generated")
SEED = 42
WEEKS = 164

END_DATE = date(2026, 12, 27)
START_DATE = END_DATE - timedelta(days=WEEKS * 7 - 1)

# SKU, Name, Category, Case Pack, MOQ,
# Lead Time, Unit Cost, Daily Demand

PRODUCTS = [
    ("P001", "India Gate Basmati Rice 1kg", "Grocery", 12, 24, 7, 110, 45),
    ("P002", "Aashirvaad Atta 1kg", "Grocery", 10, 20, 5, 45, 35),
    ("P003", "Tata Salt 1kg", "Grocery", 20, 40, 10, 22, 28),
    ("P004", "Toor Dal 1kg", "Grocery", 12, 24, 7, 150, 22),
    ("P005", "Amul Taaza Milk 500ml", "Dairy", 12, 24, 2, 25, 65),
    ("P006", "Amul Butter 100g", "Dairy", 10, 20, 3, 50, 40),
    ("P007", "Amul Cheese 200g", "Dairy", 6, 12, 3, 110, 25),
    ("P008", "Lay's Classic Salted 50g", "Snacks", 24, 48, 5, 15, 75),
    ("P009", "Kurkure Masala Munch 90g", "Snacks", 20, 40, 7, 25, 55),
    ("P010", "Britannia Good Day 100g", "Snacks", 12, 24, 5, 25, 48),
    ("P011", "Amul Greek Yogurt 100g", "Dairy", 12, 24, 3, 45, 30),
    ("P012", "Haldiram's Millet Chips 100g", "Snacks", 24, 48, 5, 35, 45),
    ("P013", "Fortune Sunflower Oil 1L", "Grocery", 12, 24, 7, 130, 40),
    ("P014", "Amul Paneer 200g", "Dairy", 12, 24, 3, 80, 32),
    ("P015", "Parle-G Biscuits 100g", "Snacks", 24, 48, 5, 10, 90),
    ("P016", "Coca-Cola 750ml", "Beverages", 12, 24, 5, 35, 55),
    ("P017", "Pepsi 750ml", "Beverages", 12, 24, 5, 35, 48),
    ("P018", "Real Mixed Fruit Juice 1L", "Beverages", 12, 24, 7, 95, 25),
    ("P019", "Tata Tea Gold 250g", "Beverages", 12, 24, 7, 120, 28),
    ("P020", "Nescafe Classic Coffee 50g", "Beverages", 12, 24, 10, 180, 18),
    ("P021", "Colgate Strong Teeth 100g", "Personal Care", 12, 24, 7, 65, 35),
    ("P022", "Dove Soap 100g", "Personal Care", 12, 24, 7, 55, 30),
    ("P023", "Head & Shoulders Shampoo 180ml", "Personal Care", 12, 24, 10, 150, 22),
    ("P024", "Lifebuoy Soap 100g", "Personal Care", 24, 48, 5, 30, 50),
    ("P025", "Himalaya Face Wash 100ml", "Personal Care", 12, 24, 7, 100, 20),
    ("P026", "Surf Excel Easy Wash 1kg", "Household", 12, 24, 7, 140, 32),
    ("P027", "Vim Dishwash Gel 500ml", "Household", 12, 24, 5, 95, 30),
    ("P028", "Harpic Toilet Cleaner 500ml", "Household", 12, 24, 7, 90, 25),
    ("P029", "Lizol Floor Cleaner 500ml", "Household", 12, 24, 7, 100, 22),
    ("P030", "Ariel Detergent 1kg", "Household", 12, 24, 10, 180, 25),
    ("P031", "Maggi Noodles 70g", "Packaged Food", 48, 96, 5, 12, 95),
    ("P032", "Kissan Tomato Ketchup 500g", "Packaged Food", 12, 24, 7, 95, 25),
    ("P033", "Kellogg's Corn Flakes 250g", "Packaged Food", 12, 24, 7, 130, 22),
    ("P034", "Quaker Oats 1kg", "Packaged Food", 12, 24, 10, 170, 18),
    ("P035", "MTR Gulab Jamun Mix 200g", "Packaged Food", 12, 24, 7, 85, 15),
    ("P036", "McCain French Fries 420g", "Frozen Food", 12, 24, 3, 110, 30),
    ("P037", "McCain Aloo Tikki 400g", "Frozen Food", 12, 24, 3, 100, 25),
    ("P038", "Safal Green Peas 500g", "Frozen Food", 12, 24, 3, 85, 28),
    ("P039", "Amul Vanilla Ice Cream 1L", "Frozen Food", 6, 12, 2, 150, 35),
    ("P040", "McCain Veg Nuggets 400g", "Frozen Food", 12, 24, 3, 120, 20),
]

STORES = [
    ("S001", "flagship", "Chennai", 1.4),
    ("S002", "standard", "Coimbatore", 1.0),
    ("S003", "express", "Madurai", 0.7),
]

NEW_PRODUCTS = {"P011", "P012"}


def write_csv(filename, header, rows):
    with (OUTPUT / filename).open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)

    print(f"{filename}: {len(rows):,} records")


def generate():
    rng = random.Random(SEED)
    OUTPUT.mkdir(parents=True, exist_ok=True)

    sales = []
    promotions = []
    holidays = []
    inventory = []

    for year in range(START_DATE.year, END_DATE.year + 2):
        for month, day, name in [
            (1, 26, "Republic Day"),
            (8, 15, "Independence Day"),
            (10, 2, "Gandhi Jayanti"),
        ]:
            holidays.append((date(year, month, day), name))

    holiday_dates = {row[0] for row in holidays}

    for product in PRODUCTS:
        sku, name, category, pack, moq, lead, cost, demand = product

        for store, _, _, multiplier in STORES:
            history_start = (
                END_DATE - timedelta(days=27)
                if sku in NEW_PRODUCTS
                else START_DATE
            )

            promo_dates = set()
            week = history_start

            while week <= END_DATE + timedelta(weeks=8):
                if rng.random() < 0.15:
                    promo_end = week + timedelta(days=6)

                    promotions.append((
                        sku, store, "Weekly Promotion",
                        week, promo_end
                    ))

                    for offset in range(7):
                        promo_dates.add(
                            week + timedelta(days=offset)
                        )

                week += timedelta(days=7)

            current = history_start

            while current <= END_DATE:
                amplitude = (
                    0.35 if category in
                    ("Beverages", "Frozen Food")
                    else 0.15
                )

                seasonal = 1 + amplitude * math.cos(
                    2 * math.pi *
                    (current.timetuple().tm_yday - 140)
                    / 365.25
                )

                weekend = 1.25 if current.weekday() >= 5 else 1.0
                promotion = 1.35 if current in promo_dates else 1.0
                holiday = 1.20 if current in holiday_dates else 1.0

                elapsed_weeks = (current - START_DATE).days / 7
                trend = 1 + 0.001 * elapsed_weeks

                expected = (
                    demand * multiplier * seasonal
                    * weekend * promotion * holiday * trend
                )

                units = max(
                    0,
                    round(rng.gauss(expected, expected * 0.10))
                )

                price = round(
                    cost * 1.25 *
                    (0.90 if current in promo_dates else 1),
                    2
                )

                sales.append((
                    sku, store, current,
                    units, round(units * price, 2)
                ))

                current += timedelta(days=1)

            on_hand = round(
                demand * multiplier * rng.uniform(0, 12)
            )

            on_order = pack * rng.randint(0, 5)

            inventory.append((
                sku, store, on_hand, on_order
            ))

    write_csv(
        "sku.csv",
        ["sku_id", "product_name", "category",
         "case_pack", "moq", "lead_time_days", "unit_cost"],
        [product[:7] for product in PRODUCTS]
    )

    write_csv(
        "store.csv",
        ["store_id", "format", "region"],
        [store[:3] for store in STORES]
    )

    write_csv(
        "sales.csv",
        ["sku_id", "store_id", "sale_date",
         "units", "net_sales"],
        sales
    )

    write_csv(
        "inventory.csv",
        ["sku_id", "store_id", "on_hand", "on_order"],
        inventory
    )

    write_csv(
        "promotion.csv",
        ["sku_id", "store_id", "name",
         "start_date", "end_date"],
        promotions
    )

    write_csv(
        "holiday.csv",
        ["holiday_date", "name"],
        holidays
    )

    print(f"\nHistorical period: {START_DATE} to {END_DATE}")
    print(f"Random seed: {SEED}")
    print("Dataset generation completed.")


if __name__ == "__main__":
    generate()