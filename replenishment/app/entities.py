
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

class SalesWeekly:
    def __init__(self, sku_id, store_id, week_start, units, net_sales, promo_flag, holiday_flag):
        self.sku_id = sku_id
        self.store_id = store_id
        self.week_start = week_start
        self.units = units
        self.net_sales = net_sales
        self.promo_flag = promo_flag
        self.holiday_flag = holiday_flag


class Forecast:
    def __init__(self, run_id, sku_id, store_id, week_start, model, units, provisional):
        self.run_id = run_id
        self.sku_id = sku_id
        self.store_id = store_id
        self.week_start = week_start
        self.model = model
        self.units = units
        self.provisional = provisional

class ReplenishmentRec:
    def __init__(self, rec_id, sku_id, store_id, created_at,
                 reorder_point, safety_stock, order_qty,
                 order_value, status, drivers):

        self.rec_id = rec_id
        self.sku_id = sku_id
        self.store_id = store_id
        self.created_at = created_at
        self.reorder_point = reorder_point
        self.safety_stock = safety_stock
        self.order_qty = order_qty
        self.order_value = order_value
        self.status = status
        self.drivers = drivers


class Approval:
    def __init__(self, approval_id, rec_id, approver,
                 decision, reason, decided_at):

        self.approval_id = approval_id
        self.rec_id = rec_id
        self.approver = approver
        self.decision = decision
        self.reason = reason
        self.decided_at = decided_at