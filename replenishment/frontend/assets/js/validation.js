
import { CONFIG } from "./config.js";

export function validateForecastForm(
    form,
    products,
    stores
) {
    const skuId = form.elements.sku_id.value;
    const storeId = form.elements.store_id.value;

    const horizon = Number(
        form.elements.horizon_weeks.value
    );

    if (!products.some(
        (product) => product.sku_id === skuId
    )) {
        return {
            valid: false,
            message: "Select a valid product."
        };
    }

    if (!stores.some(
        (store) => store.store_id === storeId
    )) {
        return {
            valid: false,
            message: "Select a valid store."
        };
    }

    if (
        !Number.isInteger(horizon) ||
        horizon !== CONFIG.FORECAST_HORIZON
    ) {
        return {
            valid: false,
            message: "Forecast horizon must be exactly 8 weeks."
        };
    }

    return {
        valid: true,
        data: {
            skuId,
            storeId,
            horizonWeeks: horizon
        }
    };
}
