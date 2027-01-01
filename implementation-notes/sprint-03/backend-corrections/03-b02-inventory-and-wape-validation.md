# B02 — Inventory and WAPE safeguards

**Task:** Backend correction — inventory and accuracy  
**Commit:** dee200a  
**Git message:** fix: Corrected inventory calculations and WAPE validation  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Corrected supplier-quantity rounding and strengthened numeric validation, while consolidating the WAPE computation.

## 2. Why we did it

An order must satisfy both case-pack multiples and MOQ. Invalid or mismatched actual/forecast values can otherwise create misleading accuracy results; duplicated WAPE implementations could diverge.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `app/accuracy/wape.py` | WAPE computation and baseline evaluation. |
| Modified | `app/services/inventory.py` | Inventory formulas, validation and status rules. |
| Modified | `tests/unit/test_inventory.py` | Automated tests for inventory. |
| Modified | `tests/unit/test_wape.py` | Automated tests for wape. |

## 4. Implementation and workflow

- Reject negative/non-finite inputs; require an allowed lead time and positive integer case pack.
- For positive demand, order quantity = ceil(max(raw quantity, MOQ) / case pack) × case pack. For raw quantity zero, return zero.
- Safety stock = Z × daily demand standard deviation × sqrt(lead time days).
- Reorder point = forecast demand per day × lead time + safety stock. Compare with on-hand + on-order.
- WAPE = sum(abs(actual − forecast)) / sum(actual) × 100. Reject empty lists, different lengths, negative/non-finite values and zero actual total.
- Retain the legacy inventory.calculate_wape(actuals, forecasts) wrapper so existing keyword-based calls still work.

## 5. Technical concepts used

Ceiling rounding, MOQ, case pack, standard deviation, input validation, function reuse and backward compatibility.

## 6. Testing and validation

22 unit tests passed initially. The first full run had 1 failure (keyword argument actuals no longer matched); the compatibility wrapper corrected it. Later full suites passed; the transcript does not show a separate final B02 test count immediately after the fix.

## 7. Limitations and follow-up

The formula currently assumes the eight-week forecast equals 56 days. Forecast accuracy is undefined when total actual demand is zero; it must not be reported as 0%.


## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat dee200a
git show dee200a
```
