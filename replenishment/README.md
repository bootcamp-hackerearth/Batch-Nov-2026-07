
# Demand Forecasting & Replenishment

## Project Details

- Project Name: Demand Forecasting & Replenishment
- Project Code: RET-CP-01
- Domain: Retail
- Sub-domain: Supply Chain & Logistics
- Process Area: Inventory & Fulfilment
- Developed By: Mohammed Shameem S
- POD: 07
- Programme: UST Training
- Sprint: Sprint 1
- Programming Language: Python
- Application Type: Command Line Interface (CLI)

## Project Overview

This project is a demand forecasting and inventory replenishment system designed for a supermarket.

The project uses historical sales data to predict future product demand and recommend the quantity of products that need to be reordered.

The main aim is to maintain the right amount of stock, reduce product shortages and avoid excess inventory.

## Problem Statement

Replenishment is based on fixed minimums and past averages, so popular items run out while slow sellers tie up stock. Forecasts ignore promotions, weather and local events.

Stock-outs lead to lost sales and poor customer satisfaction. Excess inventory increases storage costs and the risk of markdowns.

This project aims to address these problems through demand forecasting and rule-based replenishment.

## Business Scenario

This project represents a supermarket business with multiple stores and different product categories.

The system will use synthetic sales and inventory data for products such as rice, cooking oil, milk, biscuits, soap and shampoo.

Historical sales, promotions, seasonal demand, supplier lead time and available inventory will be considered while generating replenishment recommendations.

## Project Objectives

- Forecast demand at SKU and store level.
- Consider promotional and seasonal demand changes.
- Predict demand for the next eight weeks.
- Reduce stock-outs and excess inventory.
- Calculate safety stock and reorder points.
- Recommend suitable order quantities.
- Consider minimum order quantity and case pack.
- Automatically approve orders within approved limits.
- Route high-value orders for manual approval.
- Evaluate forecast accuracy using WAPE.
- Provide understandable replenishment explanations.

## Planned Functional Requirements

| ID | Functionality |
|---|---|
| F-01 | Sales data ingestion and validation |
| F-02 | Feature engineering |
| F-03 | Seasonal baseline forecasting |
| F-04 | LightGBM demand forecasting |
| F-05 | Forecast accuracy evaluation |
| F-06 | Replenishment recommendations |
| F-07 | Order approval workflow |
| F-08 | Recommendation explanations |
| F-09 | New product forecasting |
| F-10 | Scheduled forecasting and replenishment |

## Key Business Rules

- Forecast horizon: 8 weeks.
- Service level: 95%.
- Safety stock Z value: 1.65.
- Auto-approval limit: INR 50,000.
- Orders above INR 50,000 require manual approval.
- Order quantities must follow MOQ and case pack rules.
- Products with less than 8 weeks of history are provisional.
- Negative sales quantities must be handled separately as returns.
- The trained model must outperform the baseline to be accepted.
- Discontinued products must not receive replenishment recommendations.

## Planned Technology Stack

- Python 3.11
- CSV files
- Pandas
- NumPy
- LightGBM
- pytest
- Git and GitHub
- GitHub Projects
- Visual Studio Code

## Project Structure

    replenishment/
    |
    |-- app/
    |   |-- api/
    |   |-- ingest/
    |   |-- features/
    |   |-- models/
    |   |-- accuracy/
    |   |-- replenish/
    |   |-- approval/
    |   |-- jobs/
    |
    |-- data/
    |   |-- sample/
    |
    |-- scripts/
    |
    |-- tests/
    |   |-- unit/
    |   |-- acceptance/
    |
    |-- .gitignore
    |-- README.md

## Planned Application Workflow

1. Load historical sales and inventory data.
2. Validate and process the input data.
3. Aggregate sales into weekly records.
4. Generate forecasting features.
5. Calculate seasonal baseline forecasts.
6. Train the LightGBM forecasting model.
7. Compare model accuracy using WAPE.
8. Generate demand forecasts.
9. Calculate safety stock and reorder points.
10. Generate replenishment recommendations.
11. Process automatic and manual approvals.
12. Display results through the CLI.

## Sprint 1 Scope

Sprint 1 focuses on implementing the core business logic using Python and verifying the functionality through automated tests.

The application will be developed incrementally according to the Sprint 1 user stories and project tasks.

The initial implementation will use CSV datasets and a command line interface.

## Initial Design Decisions

- Supermarket is selected as the business scenario.
- Synthetic datasets will be used for development.
- Forecasting will be performed at SKU-store-week level.
- Python modules will be separated by functionality.
- CLI will be used to demonstrate Sprint 1 features.
- GitHub Projects will be used for task tracking.

## References

- RET-CP-01 Business Requirements Document (BRD)
- RET-CP-01 Technical Design Document (TDD)
- RET-CP-01 Problem Statement (PS)
- POD 07 Sprint 1 User Story Workbook

## Current Status

Sprint 1 - In Progress

The project repository and initial folder structure have been created. Core Python implementation is yet to be started.
