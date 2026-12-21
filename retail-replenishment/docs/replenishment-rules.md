# Replenishment Rules

## Inputs

SKU configuration: case pack, minimum order quantity, lead time and unit cost.

Sales history: weekly units for the selected SKU and store.

Inventory: on-hand, on-order and reserved units.

Configuration: service-level Z and approval threshold.

## Calculation sequence

1. Convert weekly units into estimated daily demand by dividing by seven.
2. Calculate average daily demand.
3. Calculate population standard deviation of daily demand.
4. Calculate safety stock using Z × standard deviation × square root of lead time.
5. Calculate reorder point from lead-time demand plus safety stock.
6. Calculate inventory position.
7. Calculate the shortage against reorder point.
8. Apply MOQ and round upward to a case-pack multiple.
9. Multiply quantity by unit cost.
10. Auto-approve at or below the configured threshold; otherwise leave pending.

## Important assumptions to explain

The current baseline assumes demand observations are independent and uses population standard deviation. It estimates daily demand from weekly totals, so it does not model within-week variation. It does not include supplier calendars, shelf capacity, expiry, multiple open purchase orders or forecast uncertainty. These are possible future improvements, not implemented behavior.
