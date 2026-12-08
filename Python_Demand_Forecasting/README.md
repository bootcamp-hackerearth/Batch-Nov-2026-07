# Python Demand Forecasting and Replenishment System

## 1. Project Overview

The **Python Demand Forecasting and Replenishment System** is a command-line application developed using Python.

The application helps supermarkets understand product demand using historical sales data and make inventory replenishment decisions.

It processes sales records, calculates demand forecasts, monitors inventory levels, and recommends order quantities based on forecasted demand and business rules.

The system uses CSV files to store product, sales, inventory, promotion, and holiday information.

## 2. Project Objectives

- Import and validate historical sales data.
- Organize sales information into weekly records.
- Generate demand-related features.
- Forecast product demand using a seasonal-naive baseline.
- Calculate demand variability using historical daily sales.
- Monitor current inventory and outstanding orders.
- Calculate reorder quantities using safety stock, lead time, MOQ, and case-pack requirements.
- Identify orders that require approval.
- Display a product-wise replenishment report through the CLI.
- Validate application functionality using unit tests.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.10+ | Application development |
| CSV | Data storage and input |
| pytest | Unit testing |
| Git | Version control |
| GitHub | Source code management |
| VS Code | Development environment |

The core application uses Python's standard library. pytest is used for testing.

## 4. Key Features

### 4.1 Product Management

- View all available products.
- Search products using Product ID.
- Display product details such as name, category, and price.
- Load purchasing details such as MOQ, case pack, lead time, and unit cost.

### 4.2 Sales Management

- Display historical sales records.
- Calculate total units sold.
- Search sales records using Product ID.
- Import and validate sales history from CSV files.

### 4.3 Inventory Management

- View current inventory.
- Search stock using Product ID.
- Identify products with low stock.
- Consider current stock and outstanding orders during replenishment calculations.

### 4.4 Demand Forecasting

- Calculate average daily demand.
- Generate a seven-day demand forecast.
- Generate an eight-week seasonal-naive forecast.
- Calculate demand variability using historical daily sales.

### 4.5 Feature Engineering

The system generates the following features:

- One-week lag (`lag_1w`)
- Four-week lag (`lag_4w`)
- Fifty-two-week lag (`lag_52w`)
- Four-week rolling mean (`rolling_mean_4w`)
- Week of year (`week_of_year`)
- Promotion flag (`promo_flag`)
- Holiday flag (`holiday_flag`)

### 4.6 Promotion and Event Adjustments

- Calculate adjusted demand using predefined promotion or event percentages.
- Use closures to create reusable demand adjustment functions.

### 4.7 Replenishment Recommendations

- Calculate eight-week forecast demand.
- Calculate daily demand variability.
- Calculate safety stock and reorder point.
- Consider current stock and outstanding orders.
- Calculate order quantity using MOQ and case-pack requirements.
- Calculate order value.
- Automatically approve orders up to ₹50,000.
- Mark orders above ₹50,000 as pending approval.

### 4.8 Replenishment Report

The application displays a product-wise replenishment report containing:

- Product ID
- Eight-week forecast
- Daily demand variability
- Current stock
- Outstanding orders
- Recommended order quantity
- Order value
- Approval status

The current report is displayed in the terminal.

## 5. CLI Menu

The application provides the following menu options:

| Option | Functionality |
|---|---|
| 1 | View Products |
| 2 | Search Product |
| 3 | View Sales History |
| 4 | Calculate Total Units Sold |
| 5 | Search Sales by Product ID |
| 6 | View Current Inventory |
| 7 | Search Product Stock |
| 8 | Check Low Stock |
| 9 | View Average Daily Demand |
| 10 | Forecast Next 7 Days |
| 11 | Calculate Promotion / Event Adjusted Demand |
| 12 | Generate Replenishment Report |
| 13 | Exit |

## 6. Project Folder Structure

```text
Python_Demand_Forecasting/
│
├── app/
│   ├── __init__.py
│   ├── baseline.py
│   ├── closures.py
│   ├── decorators.py
│   ├── demand_variability.py
│   ├── entities.py
│   ├── events.py
│   ├── exceptions.py
│   ├── features.py
│   ├── forecasting.py
│   ├── importer.py
│   ├── inventory.py
│   ├── products.py
│   ├── reorder_decision.py
│   ├── replenishment.py
│   ├── replenishment_report.py
│   ├── sales.py
│   └── wape.py
│
├── data/
│   ├── features.csv
│   ├── holidays.csv
│   ├── inventory.csv
│   ├── products.csv
│   ├── promotions.csv
│   └── sales.csv
│
|
├── tests/
│   ├── test_baseline.py
│   ├── test_demand_variability.py
│   ├── test_exceptions.py
│   ├── test_features.py
│   ├── test_forecasting.py
│   ├── test_importer.py
│   ├── test_reorder_decision.py
│   └── test_wape.py
│
├── .gitignore
├── README.md
├── generate_history.py
└── main.py
```


## 7. Module Description

| Module | Description |
|---|---|
| `main.py` | Entry point of the CLI application |
| `products.py` | Loads, displays, and searches products |
| `sales.py` | Handles sales history and sales calculations |
| `inventory.py` | Displays inventory and checks low stock |
| `importer.py` | Imports, validates, and aggregates sales data |
| `features.py` | Generates demand-related features |
| `baseline.py` | Generates seasonal-naive forecasts |
| `forecasting.py` | Handles average demand and seven-day forecasts |
| `demand_variability.py` | Calculates daily demand standard deviation |
| `reorder_decision.py` | Calculates reorder quantity and approval status |
| `replenishment_report.py` | Integrates forecasts, inventory, and reorder decisions |
| `wape.py` | Calculates Weighted Absolute Percentage Error |
| `events.py` | Handles promotion and event demand adjustments |
| `entities.py` | Defines product-related classes |
| `exceptions.py` | Defines custom exceptions |
| `decorators.py` | Contains decorator functionality |
| `closures.py` | Contains reusable demand adjustment closures |
| `replenishment.py` | Contains the earlier replenishment implementation |

## 8. Python Concepts Implemented

### Variables and Data Types
Used to store product information, sales values, inventory quantities, and forecast results.

### Data Structures
Lists, tuples, sets, and dictionaries are used to store and process application data.

### Functions
Functions divide the application into smaller reusable operations.

### Comprehensions
Used to create collections in a concise manner.

### Object-Oriented Programming
Implemented using classes, objects, constructors, encapsulation, inheritance, and abstraction.

### Inheritance and Method Overriding
Implemented through product classes that inherit from a common product class and provide their own method implementations.

### Decorators
Used to execute additional functionality around forecast calculations.

### Closures
Used to create reusable demand adjustment functions that remember a selected percentage.

### Generators
Used to generate sales records one at a time.

### Exception Handling
Used to handle errors such as missing files and invalid product searches.

### Context Managers
Used with Python's `with` statement for file handling.

### Type Hints
Used to indicate expected parameter and return types in functions.

### Modules and Packages
The application is organized into separate Python modules under the `app` package.

### Unit Testing
pytest is used to test forecasting, importing, feature engineering, replenishment calculations, demand variability, and exception handling.

## 9. Data Files

The application uses six CSV files.

### products.csv

Stores product and purchasing information:

- Product ID
- Product name
- Category
- Selling price
- Case pack
- Minimum order quantity (MOQ)
- Lead time
- Unit cost

### sales.csv

Stores historical sales information:

- SKU ID
- Store ID
- Sales date
- Units sold
- Net sales

### inventory.csv

Stores inventory information:

- Product ID
- Store ID
- Current stock
- Outstanding order quantity

### features.csv

Stores the generated demand-related features, including lag values, rolling averages, promotion flags, and holiday flags.

### promotions.csv

Stores promotion information used during feature engineering.

### holidays.csv

Stores holiday information used during feature engineering.

**Sample data note:** The purchasing values in `products.csv` are demonstration values, not verified supplier quotations. The current inventory sample contains records for store S001. Historical sales data includes S001 and S002.

## 10. Demand Forecasting Methodology

The application supports both average-based forecasting and seasonal-naive forecasting.

### 10.1 Average Daily Demand

Average daily demand is calculated using historical sales records.

**Formula:**

```text
Average Daily Demand = Total Units Sold / Number of Sales Records
```

### 10.2 Seven-Day Forecast

```text
Seven-Day Forecast = Average Daily Demand × 7
```

### 10.3 Seasonal-Naive Baseline

The seasonal-naive baseline uses the previous year's corresponding weekly demand and adjusts it using recent demand trends.

The ratio is calculated as:

```text
Ratio =
Sum of units in weeks t-4 to t-1
--------------------------------
Sum of units in weeks t-56 to t-53
```

If the denominator is zero, the ratio is set to 1.0.

The forecast is:

```text
Forecast[t] = Units[t-52] × Ratio
```

The eight-week forecasting function applies the same seasonal adjustment to the corresponding eight weeks.

### 10.4 Weighted Absolute Percentage Error (WAPE)

WAPE is calculated to measure forecast error.

```text
WAPE =
Sum of Absolute Forecast Errors
--------------------------------
       Sum of Actual Units
```

If the sum of actual units is zero, WAPE is undefined.

The WAPE calculation is implemented as a separate function. A complete model comparison or model-selection workflow is not currently included.

## 11. Replenishment Methodology

The replenishment calculation uses the eight-week forecast, daily demand variability, lead time, and inventory information.

### Step 1: Calculate Daily Demand

```text
Daily Demand = Eight-Week Forecast / 56
```

### Step 2: Calculate Safety Stock

```text
Safety Stock = 1.65 × Daily Sigma × √Lead Time
```

### Step 3: Calculate Reorder Point

```text
Reorder Point =
(Daily Demand × Lead Time) + Safety Stock
```

### Step 4: Calculate Stock Position

```text
Stock Position = Current Stock + Outstanding Orders
```

If stock position is greater than or equal to the reorder point, no reorder is recommended.

### Step 5: Calculate Order Quantity

```text
Raw Order =
Eight-Week Forecast + Safety Stock - Stock Position
```

The final order quantity respects the MOQ and case-pack requirements:

```text
Order Quantity =
Maximum of:
MOQ
and
Rounded-up Raw Order to the next Case Pack Multiple
```

### Step 6: Calculate Order Value

```text
Order Value = Order Quantity × Unit Cost
```

### Step 7: Approval Status

- If order value is less than or equal to ₹50,000, the order is automatically approved.
- If order value is greater than ₹50,000, the order is marked as pending approval.

## 12. Installation and Setup

### Prerequisites

- Python 3.10 or later
- Visual Studio Code
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07.git
```

### Step 2: Navigate to the Project Directory

```bash
cd Batch-Nov-2026-07
```

### Step 3: Switch to Your Branch

```bash
git checkout dhanush/snackmart-capstone
```

### Step 4: Navigate to the Project Folder

```bash
cd Python_Demand_Forecasting
```

### Step 5: Install pytest

```bash
python -m pip install pytest
```

The core application uses Python's standard library. pytest is required for running unit tests.
## 13. Running the Application

Execute the following command from the `Python_Demand_Forecasting` directory:

```bash
python main.py
```

The CLI menu will appear.

Select the required option by entering its corresponding number.

To exit the application, select option 13.

## 14. Running Unit Tests

The project uses pytest for unit testing.

Execute:

```bash
python -m pytest -v
```

The test suite covers:

- Sales data importing and validation.
- Weekly sales aggregation.
- Feature engineering.
- Seasonal-naive forecasting.
- Demand variability calculations.
- Reorder quantity and approval calculations.
- WAPE calculations.
- Forecasting and exception handling.

**Latest verified test result:**

```text
36 passed
```

## 15. Generated Output

The application generates output through the CLI, including:

- Product details.
- Sales summaries.
- Inventory information.
- Average daily demand.
- Seven-day demand forecasts.
- Promotion and event-adjusted demand.
- Eight-week replenishment forecasts.
- Product-wise reorder recommendations.
- Order values and approval statuses.

Option 12 displays the replenishment report directly in the terminal.

## 16. Error Handling

The application includes error handling for common situations, including:

- Missing CSV files.
- Missing required CSV columns.
- Invalid dates and numeric values.
- Negative sales units.
- Invalid product IDs.
- Invalid replenishment inputs.
- Invalid user input.

A custom exception named `ProductNotFoundError` is used when a requested product cannot be found.

## 17. Limitations

- The application uses CSV files instead of a database.
- The application runs through a command-line interface.
- The seven-day forecast and eight-week seasonal-naive forecast use different forecasting approaches.
- Seasonal-naive forecasting depends on the availability of historical weekly data.
- Daily demand variability treats missing sales dates as zero demand.
- Inventory data currently covers store S001 only.
- Purchasing values are demonstration values and should be replaced with verified supplier information for real-world use.
- The replenishment report is currently displayed in the terminal rather than saved by option 12 as a new CSV file.
- WAPE is implemented, but automated model comparison is not included.
- Machine-learning forecasting is not included in the current implementation.

## 18. Future Enhancements

The project can be extended with:

- Database integration.
- Advanced forecasting algorithms.
- Forecast accuracy comparison.
- Automated replenishment report export.
- Graphical dashboards.
- Automated inventory updates.
- Supplier integration.
- User authentication and role-based access.

## 19. Conclusion

The Demand Forecasting and Replenishment System demonstrates how Python programming concepts can be applied to a practical supermarket inventory management problem.

The application combines product management, sales processing, inventory monitoring, demand forecasting, feature engineering, demand variability calculations, and replenishment recommendations in a single CLI-based system.

The project also demonstrates modular programming, Object-Oriented Programming, decorators, closures, generators, exception handling, CSV file processing, and unit testing.

It provides a foundation for developing more advanced demand forecasting and inventory management applications.

---

**Project Type:** Python CLI Application  
**Programming Language:** Python 3.10+
**Testing Framework:** pytest  
**Version Control:** Git and GitHub