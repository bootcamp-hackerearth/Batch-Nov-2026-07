POD 07 – Demand Forecasting & Replenishment

Sprint 2 – Common Collaboration Module

Domain: Supermarket
Technology: Python, pytest, Git and GitHub

Project Overview

The common replenishment module calculates inventory requirements using forecast demand, safety stock, inventory position, supplier constraints and approval rules.

The module is designed as reusable Python business logic that can be integrated into individual Flask API projects.

Objectives

- Calculate daily demand and safety stock.
- Identify products requiring replenishment.
- Calculate order quantities using MOQ and case pack constraints.
- Determine order value and approval status.
- Generate recommendations with supporting explanations.

Team Contributions

Member| Responsibility
Dhanushwaran S| Demand calculation, safety stock and integration testing
Dhanushya M| Inventory calculation, replenishment eligibility and demonstration
Aftab Muhammad| Order quantity, MOQ, case pack rounding and documentation
Antony CJ| Order value, approval workflow and merge conflict resolution
Mohammed Shameem S| Recommendation engine and coordination

Project Structure

pod07_collaboration/
├── replenishment_rules/
│   ├── __init__.py
│   ├── config.py
│   ├── demand.py
│   ├── inventory.py
│   ├── quantity.py
│   ├── approval.py
│   └── engine.py
├── tests/
│   ├── test_config.py
│   ├── test_demand.py
│   ├── test_inventory.py
│   ├── test_quantity.py
│   ├── test_approval.py
│   ├── test_engine.py
│   └── test_integration.py
├── demo.py
├── requirements.txt
├── .gitignore
└── README.md

Business Rules

Calculation| Formula
Daily demand| 8-week forecast / 56
Safety stock| 1.65 × daily standard deviation × square root of lead time
Inventory position| On hand + on order
Reorder point| Daily demand × lead time + safety stock
Raw order quantity| Forecast + safety stock − inventory position
Final order quantity| Round up the MOQ-adjusted quantity to a case pack multiple
Order value| Order quantity × unit cost

Orders valued at or below INR 50,000 are automatically approved. Orders above INR 50,000 require approval.

Setup

Run the following commands from the pod07_collaboration folder.

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Run the Demonstration

python demo.py

Run Automated Tests

python -m pytest -v

Demonstration Scenarios

Scenario| Expected Result
Automatic approval| 546 units, INR 32,760, auto_approved
Pending approval| 546 units, INR 54,600, pending
Sufficient inventory| No recommendation
Invalid forecast| No recommendation

Collaboration Workflow

- Created a dedicated common collaboration branch.
- Developed individual modules using separate feature branches.
- Conducted peer reviews through GitHub pull requests.
- Merged individual contributions into the common branch.
- Demonstrated controlled merge conflict resolution while preserving both contributions.
- Verified the integrated modules using automated tests and a runnable demonstration.

Scope

This common module focuses on reusable replenishment business logic. Flask routes, database persistence and API testing are handled separately in the individual Sprint 2 projects.

Repository

https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07

Common branch: pod07-sprint2-replenishment

## Final Collaboration Verification

- All five member contributions successfully integrated.
- Controlled merge conflict resolved successfully.
- Both configuration changes preserved.
- Approval threshold remains INR 50,000.
- All 90 automated tests passed.
- All four demonstration scenarios verified.
- Common replenishment module development completed.