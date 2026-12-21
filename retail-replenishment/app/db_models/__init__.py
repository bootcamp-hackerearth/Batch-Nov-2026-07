def register_models():
    from app.db_models.sku import SKU
    from app.db_models.store import Store
    from app.db_models.sales_weekly import SalesWeekly
    from app.db_models.forecast import Forecast
    from app.db_models.replenishment_rec import ReplenishmentRec
    from app.db_models.approval import Approval
    from app.db_models.inventory_position import InventoryPosition
    return (SKU, Store, SalesWeekly, Forecast, ReplenishmentRec, Approval, InventoryPosition)
