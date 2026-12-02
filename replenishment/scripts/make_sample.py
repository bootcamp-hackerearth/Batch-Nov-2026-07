import csv
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'sample'
END = date(2026, 11, 29)
NEW_PRODUCTS = {'SKU007', 'SKU010'}


def read_csv(name):
    with (DATA / name).open(newline='', encoding='utf-8') as file:
        return list(csv.DictReader(file))


def write_csv(name, header, rows):
    with (DATA / name).open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def generate():
    random.seed(42)
    products = read_csv('sku.csv')
    stores = read_csv('store.csv')
    settings = {r['sku_id']: r for r in read_csv('product_details.csv')}
    factors = {'flagship': 1.2, 'standard': 1.0, 'express': 0.8}
    start = END - timedelta(days=112 * 7 - 1)
    sample_start = END - timedelta(days=60 * 7 - 1)
    promotions = []
    for week in range(120):
        if week % 5 == 0:
            monday = start + timedelta(weeks=week)
            for store in stores:
                promotions.append((products[week % len(products)]['sku_id'], store['store_id'], monday, monday + timedelta(days=3)))
    write_csv('promotions.csv', ['sku_id','store_id','start_date','end_date'], promotions)
    holidays = [(date(y,m,d), name) for y in (2024,2025,2026,2027) for m,d,name in [(1,26,'Republic Day'),(8,15,'Independence Day'),(10,2,'Gandhi Jayanti')]]
    write_csv('holidays.csv',['holiday_date','name'], holidays)
    holiday_dates = {d for d, name in holidays}
    active = set()
    for sku, store, first, last in promotions:
        for offset in range((last-first).days+1):
            active.add((sku,store,first+timedelta(days=offset)))
    rows = []
    weekly = {}
    for offset in range(112*7):
        day = start + timedelta(days=offset)
        for product in products:
            sku = product['sku_id']
            if sku in NEW_PRODUCTS and day < END-timedelta(days=34):
                continue
            detail = settings[sku]
            for store in stores:
                sid = store['store_id']
                demand = int(detail['daily_demand']) * factors[store['format']]
                if day.weekday() >= 5:
                    demand *= 1.2
                if day.month in (10,11):
                    demand *= 1.15
                if (sku,sid,day) in active:
                    demand *= 1.3
                if day in holiday_dates:
                    demand *= 1.1
                units = max(0, round(demand + random.randint(-3,3)))
                sales = units * int(detail['selling_price'])
                rows.append((sku,sid,day,units,f'{sales:.2f}'))
                if day >= sample_start:
                    monday = day-timedelta(days=day.weekday())
                    key = (sku,sid,monday)
                    if key not in weekly:
                        weekly[key] = [0,0,0,False]
                    values = weekly[key]
                    values[0] += units
                    values[1] += sales
                    values[2] += int((sku,sid,day) in active)
                    values[3] |= day in holiday_dates
    header = ['sku_id','store_id','sale_date','units','net_sales']
    sample = [row for row in rows if row[2] >= sample_start]
    write_csv('sales_daily_sample.csv',header,sample)
    write_csv('sales_history.csv',header,rows)
    write_csv('sales_sample.csv',['sku_id','store_id','week_start','units','net_sales','promo_flag','holiday_flag'],[( *key, v[0], f'{v[1]:.2f}', int(v[2]>=3),int(v[3])) for key,v in sorted(weekly.items())])
    write_csv('returns_sample.csv',header,[('SKU001','STR001',date(2026,11,25),-3,'-900.00')])
    write_csv('inventory.csv',['sku_id','store_id','on_hand','on_order'],[(p['sku_id'],s['store_id'],random.randint(5,180),random.choice([0,12,24])) for p in products for s in stores])
    print('Daily sample records:',len(sample))
    print('Extended daily records:',len(rows))
    print('Weekly sample records:',len(weekly))


if __name__ == '__main__':
    generate()
