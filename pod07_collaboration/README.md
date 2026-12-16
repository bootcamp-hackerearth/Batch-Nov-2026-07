# POD 07 — Sprint 2 Team Collaboration

## Project

Demand Forecasting & Replenishment

## Common Module

Replenishment Rules & Recommendation Engine

## Objective

Develop reusable replenishment business logic that respects demand, inventory, supplier constraints and approval thresholds.

## Team Members

| Member | Responsibility |
|---|---|
| Mohammed Shameem S | Recommendation engine and integration |
| Dhanushwaran S | Demand and safety stock |
| Dhanushya M | Inventory and reorder decision |
| Aftab Muhammad | MOQ and case pack rounding |
| Antony CJ | Order value and approval rules |

## Requirements

- F-06: Replenishment recommendation
- F-07: Initial approval status and order value
- F-08: Recommendation explanations
- R-01, R-02, R-03, R-06 and R-08

## Sprint 2 Acceptance Tests

- S2-T21: T-02 — Safety stock calculation
- S2-T24: T-03 — Case pack rounding
- S2-T24: T-04 — Approval threshold boundary
- S2-T24: T-05 — Approval threshold above

## Common Branch

`pod07-sprint2-replenishment`

All feature pull requests must target the common collaboration branch, not main.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Testing

```powershell
python -m pytest -v
```