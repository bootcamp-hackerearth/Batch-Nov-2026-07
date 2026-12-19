# POD 07 - Demand Forecasting & Replenishment

## Project Overview

A common Python module developed for supermarket demand forecasting and replenishment. It generates replenishment recommendations based on forecast demand, inventory availability, safety stock, ordering constraints and approval rules.

## Team Members

| Member | Contribution |
|---|---|
| Dhanushwaran S | Demand calculation and integration testing |
| Dhanushya M | Inventory calculation and demonstration |
| Aftab Muhammad | Order quantity calculation and documentation |
| Antony CJ | Approval workflow and merge conflict resolution |
| Mohammed Shameem S | Recommendation engine and configuration |

## Features

- Daily demand and safety stock calculation
- Inventory position and reorder point calculation
- Replenishment eligibility validation
- MOQ and case pack rounding
- Order value calculation
- Automatic and manual approval workflow
- Replenishment recommendation generation
- Automated testing and runnable demonstration

## Technologies Used

- Python
- pytest
- Git
- GitHub

## Business Rules

| Parameter | Value |
|---|---|
| Forecast horizon | 8 weeks (56 days) |
| Safety stock factor | 1.65 |
| Order quantity | Based on MOQ and case pack |
| Automatic approval | At or below INR 50,000 |
| Pending approval | Above INR 50,000 |

## Project Structure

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
    ├── README.md
    └── .gitignore

## Setup Instructions

Create a virtual environment:

    python -m venv .venv

Activate the virtual environment:

    .venv\Scripts\Activate.ps1

Install the required dependencies:

    python -m pip install -r requirements.txt

## Run the Application

    python demo.py

The demonstration covers the following scenarios:

| Scenario | Expected Result |
|---|---|
| Automatic approval | Order automatically approved |
| Pending approval | Order requires manual approval |
| Sufficient inventory | No recommendation generated |
| Invalid forecast | No recommendation generated |

## Run the Tests

    python -m pytest -v

## Git Collaboration

**Repository:** bootcamp-hackerearth/Batch-Nov-2026-07

**Common Branch:** pod07-sprint2-replenishment

Each team member developed their assigned functionality using independent feature branches. Changes were reviewed and integrated through pull requests.

A controlled merge conflict was created and resolved in the approval threshold configuration, preserving both contributions without changing the business logic.

## Final Collaboration Verification

- All five member contributions integrated.
- Feature branches and pull requests completed.
- Peer reviews completed.
- Controlled merge conflict resolved.
- Approval threshold remains INR 50,000.
- Integration tests and demonstration program included.
- Project documentation completed.

## Project Scope

This is a standalone replenishment calculation module designed for reuse in individual capstone projects. Flask API integration, database persistence and forecast model development are outside the scope of this common module.

---

**Developed by POD 07 | UST Training | Sprint 2**