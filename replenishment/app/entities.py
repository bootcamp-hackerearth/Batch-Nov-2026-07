
class Product:
    def __init__(self, sku_id, category, case_pack, moq, lead_time_days, unit_cost):
        self.sku_id = sku_id
        self.category = category
        self.case_pack = case_pack
        self.moq = moq
        self.lead_time_days = lead_time_days
        self.unit_cost = unit_cost


class Store:
    def __init__(self, store_id, format, region):
        self.store_id = store_id
        self.format = format
        self.region = region
