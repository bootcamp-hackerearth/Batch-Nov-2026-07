# Demand Forecasting and Replenishment - Sprint 1

## Project Overview

This project is a Python-based command-line application designed to help supermarkets estimate product demand, monitor inventory levels and generate replenishment recommendations.

The application uses historical sales data and expected sales conditions to calculate future demand and recommend suitable order quantities.

## Problem Statement

Supermarkets often face stock shortages and excess inventory due to fixed reorder levels and traditional sales averages. Changes in demand caused by discounts, weather conditions, local events and festivals may not be considered in traditional inventory planning.

This project provides a simple approach to forecasting demand and recommending replenishment quantities based on available stock, supplier lead time and minimum order quantity.

## Project Objectives

- Display supermarket products and historical sales.
- Calculate average daily demand.
- Adjust demand based on expected sales conditions.
- Identify low-stock and excess-stock products.
- Generate replenishment recommendations.
- Manage order approvals and rejections.
- Evaluate forecast accuracy using Mean Absolute Error.
- Verify application functionality using automated tests.

## Technologies Used

- Python
- Python Standard Library
- Requests
- pytest
- Git and GitHub
- GitHub Projects
- Visual Studio Code

## Project Structure

```text
demand_replenishment/
    main.py
    data.py
    models.py
    utils.py
    forecast.py
    replenishment.py
    approvals.py
    accuracy.py
    api.py
    requirements.txt
    README.md
    .gitignore
    tests/
        test_forecast.py
        test_replenishment.py
        test_models.py
        test_accuracy.py
        test_cli.py
```

## Module Description

| Module | Description |
|---|---|
| main.py | Main CLI menu and application integration |
| data.py | Sample products and historical sales data |
| models.py | Product and replenishment order classes |
| utils.py | Decorators, grouping and sorting |
| forecast.py | Basic and adjusted demand forecasting |
| replenishment.py | Inventory analysis and order recommendations |
| approvals.py | Order approval, rejection and report generation |
| accuracy.py | Forecast accuracy evaluation using MAE |
| api.py | External sample product retrieval using HTTP requests |
| tests/ | Automated tests for application functionality |

## Installation and Execution

Open PowerShell inside the demand_replenishment folder.

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required packages:

```powershell
python -m pip install -r requirements.txt
```

Run the application:

```powershell
python main.py
```

## Application Menu

```text
1. View Products
2. View Sales History
3. View Categories
4. Search Product
5. Group Products by Category
6. View Category Summary
7. Sort Products by Demand
8. Calculate Product Demand
9. Check Inventory Status
10. View Low-Stock Products
11. Recommend Replenishment
12. View Replenishment Orders
13. Manage Order Approvals
14. Save Order Report
15. View External Sample Products
16. Evaluate Forecast Accuracy
17. Exit
```

## Demand Forecasting

The application calculates basic demand using the average of historical sales.

Basic Demand = Total Historical Sales / Number of Days

Adjusted Demand = Basic Demand × (1 + Adjustment Factor)

The application supports the following sample sales conditions:

| Sales Condition | Adjustment |
|---|---:|
| Regular sales | 0% |
| Discounts and special offers | 25% |
| Hot weather conditions | 15% |
| Nearby events and celebrations | 20% |
| Festival and seasonal sales | 10% |

These percentages are predefined assumptions used for learning and demonstration.

## Replenishment Calculation

Required Stock = Daily Demand × Supplier Lead Time, rounded upward.

Stock Shortage = Maximum of zero and the difference between required stock and available stock.

When a shortage exists, the recommended order quantity is the greater of the shortage and the supplier's minimum order quantity. Otherwise, no order is required.

### Sample Result

| Product Information | Value |
|---|---|
| Product | Rice |
| Basic daily demand | 12 units |
| Sales condition | Discounts and special offers |
| Adjusted daily demand | 15 units |
| Current stock | 20 units |
| Supplier lead time | 3 days |
| Required stock | 45 units |
| Minimum order quantity | 10 units |
| Recommended order | 25 units |
| Estimated order cost | Rs. 1500 |

## Order Management

Replenishment orders are initially created with a Pending status. Users can review, approve or reject orders through the CLI.

Order reports can be exported to the orders.txt file.

## Forecast Accuracy

Mean Absolute Error (MAE) is used to evaluate the basic forecasting method.

The historical sales data is divided into training and testing data. The predicted sales are compared with the actual testing sales to calculate the average absolute error.

A lower MAE indicates a smaller prediction error.

## Automated Testing

Run all tests using:

```powershell
python -m pytest -q
```

Test results:

| Test Category | Passed |
|---|---:|
| Forecasting | 9 |
| Replenishment | 12 |
| Product and order models | 7 |
| Forecast accuracy | 5 |
| CLI functionality | 11 |
| Total | 44 |

## Python Concepts Applied

- Variables and data types
- Conditional statements and loops
- Strings and functions
- Lists, tuples, sets and dictionaries
- Collections and sorting
- Decorators and closures
- Classes and objects
- Encapsulation, abstraction, inheritance and polymorphism
- Method overriding and dunder methods
- Generators
- HTTP requests and JSON handling
- Exception handling
- Context managers and file handling
- Type hints
- pytest fixtures and parameterized testing

## Version Control and Agile

The project is developed using Git and GitHub. Development activities are organized into ten user stories using GitHub Projects across a three-week learning schedule.

## Sprint 1 Scope and Limitations

- Command-line application only.
- Uses predefined sample supermarket data.
- Uses simple historical average forecasting.
- Demand adjustment percentages are illustrative assumptions.
- Orders are stored in memory during application execution.
- Exported reports are not automatically loaded when the application restarts.
- Order approval does not represent supplier delivery or update available stock.
- External API data is used for demonstration only.
- No database, machine learning model or web interface is included.

## Conclusion

This project demonstrates how fundamental Python concepts can be applied to a practical supermarket demand forecasting and replenishment problem. It combines forecasting, inventory analysis, order management and automated testing into a modular command-line application.