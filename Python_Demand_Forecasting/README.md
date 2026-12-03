# Demand Forecasting and Replenishment System

## 1. Project Overview

The Demand Forecasting and Replenishment System is a Python-based Command-Line Interface (CLI) application developed to analyze historical sales data, monitor inventory levels, forecast future product demand, and generate replenishment recommendations.

The application uses CSV files to store product information, sales history, and inventory details. It calculates average daily demand for each product and estimates the demand for the next seven days.

It also considers the impact of promotions and local events on product demand and generates a replenishment report to identify products that require additional stock.

This project demonstrates the practical application of Python programming fundamentals, Object-Oriented Programming (OOP), functions, decorators, closures, generators, exception handling, file handling, and unit testing.

## 2. Project Objectives

The main objectives of this project are:

- To manage product information using Python.
- To read and process historical sales records from CSV files.
- To monitor available inventory levels.
- To identify products with low stock.
- To calculate average daily demand for each product.
- To forecast product demand for the next seven days.
- To adjust demand based on promotions and local events.
- To calculate the quantity of stock required for replenishment.
- To generate replenishment reports in CSV format.
- To implement unit testing using pytest.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.10 | Application development |
| CSV | Data storage and processing |
| VS Code | Development environment |
| Git | Version control |
| GitHub | Source code management |
| pytest | Unit testing |

## 4. Project Features

### 4.1 Product Management

- Load product details from `products.csv`.
- Display all available products.
- Search products using product IDs.
- Handle invalid product searches using custom exceptions.

### 4.2 Sales Management

- Load historical sales records from `sales.csv`.
- Display sales history.
- Calculate total units sold.
- Search sales records using product IDs.
- Generate sales records using Python generators.

### 4.3 Inventory Management

- Load inventory information from `inventory.csv`.
- Display current inventory levels.
- Search stock using product IDs.
- Identify products with low stock levels.

### 4.4 Demand Forecasting

- Calculate average daily demand for each product.
- Display average demand.
- Forecast demand for the next seven days.
- Use historical sales records for demand calculations.

### 4.5 Promotion and Event-Based Demand Adjustment

The application adjusts demand based on selected events.

| Event | Demand Adjustment |
|---|---:|
| Promotion | 20% increase |
| Local Event | 15% increase |
| Weather Impact | 10% increase |

The demand adjustment functionality uses Python closures to apply percentage-based changes.

### 4.6 Replenishment Report Generation

- Calculate expected demand for the next seven days.
- Compare expected demand with available stock.
- Calculate the additional stock required.
- Identify products that require replenishment.
- Generate a CSV replenishment report.

The generated report is stored in the `reports/` directory.

## 5. Command-Line Menu

The application provides the following 13 menu options:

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

Users can select an option from the menu to perform the corresponding operation.

## 6. Project Folder Structure

```text
Python_Demand_Forecasting/
│
├── main.py
├── README.md
├── .gitignore
│
├── app/
│   ├── __init__.py
│   ├── products.py
│   ├── sales.py
│   ├── inventory.py
│   ├── forecasting.py
│   ├── events.py
│   ├── replenishment.py
│   ├── entities.py
│   ├── decorators.py
│   ├── closures.py
│   └── exceptions.py
│
├── data/
│   ├── products.csv
│   ├── sales.csv
│   └── inventory.csv
│
├── tests/
│   ├── test_forecasting.py
│   └── test_exceptions.py
│
└── reports/
    └── replenishment_report.csv
```

## 7. Module Description

| File | Description |
|---|---|
| `main.py` | Main entry point of the CLI application. Displays the menu and connects application modules. |
| `products.py` | Loads, displays, and searches product information. |
| `sales.py` | Processes sales records, calculates total units sold, and generates records. |
| `inventory.py` | Loads, displays, and searches inventory information and identifies low stock. |
| `forecasting.py` | Calculates average daily demand and forecasts seven-day demand. |
| `events.py` | Adjusts product demand based on promotions and events. |
| `replenishment.py` | Calculates required stock and generates replenishment reports. |
| `entities.py` | Defines product classes using Object-Oriented Programming. |
| `decorators.py` | Defines a decorator to display messages around forecast execution. |
| `closures.py` | Implements reusable demand adjustment functionality using closures. |
| `exceptions.py` | Defines custom exceptions for application errors. |

## 8. Python Concepts Implemented

This project applies the following Python concepts:

### Variables and Data Types
Used to store product IDs, product names, prices, sales quantities, inventory levels, and demand values.

### Conditional Statements
Used to check product availability, identify low-stock items, handle user selections, and determine replenishment requirements.

### Loops
Used to iterate through product records, sales data, inventory details, and forecasting results.

### String Handling
Used to format output messages, display product information, and present reports using f-strings.

### Functions
Used to organize application operations into reusable functions.

### Scope
Used to manage local and global variables across different functions and modules.

### Lists and Dictionaries
Used to store product details, sales records, inventory information, and calculated demand values.

### Object-Oriented Programming
Implemented using classes, objects, constructors, encapsulation, inheritance, and abstraction.

### Inheritance and Method Overriding
Implemented through product classes that inherit from a common product class and provide their own implementations of methods.

### Decorators
Used to display messages before and after forecast calculation.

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
pytest is used to test demand forecasting calculations, closure functionality, and custom exception handling.

## 9. Data Files

The application uses three CSV files.

### products.csv

Stores product information such as:

- Product ID
- Product name
- Category
- Price

### sales.csv

Stores historical sales information such as:

- Product ID
- Sales date
- Units sold
- Sales amount

### inventory.csv

Stores inventory information such as:

- Product ID
- Available stock

The CSV files are used as the input data sources for the application.

## 10. Demand Forecasting Methodology

The application calculates average daily demand using historical sales records.

**Average Daily Demand:**

Average Daily Demand = Total Units Sold / Number of Sales Records

**Seven-Day Demand Forecast:**

Forecasted Demand = Average Daily Demand × 7

The estimated seven-day demand is compared with available inventory to calculate the required replenishment quantity.

**Replenishment Quantity:**

Replenishment Quantity = Maximum of (0, Forecasted Demand − Available Stock), rounded up to the next whole unit.

If the available inventory is sufficient to meet the forecasted demand, the replenishment quantity is zero.

## 11. Installation and Setup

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
cd Batch-Nov-2026-07/Python_Demand_Forecasting
```

### Step 3: Install pytest

```bash
python -m pip install pytest
```

The main application uses Python's standard library and does not require additional third-party packages for its core functionality.

## 12. Running the Application

Execute the following command from the `Python_Demand_Forecasting` directory:

```bash
python main.py
```

The CLI menu will appear.

Select the required option by entering its corresponding number.

To exit the application, select option 13.

## 13. Running Unit Tests

The project uses pytest for unit testing.

Execute the following command from the `Python_Demand_Forecasting` directory:

```bash
python -m pytest -v
```

The test suite covers:

- Average demand calculation.
- Demand adjustment using closures.
- Custom exception handling for invalid product searches.

A successful test execution displays the passed test cases and the final test summary.

## 14. Generated Output

When the user selects option 12, the application generates a replenishment report.

**Output file:**

```text
reports/replenishment_report.csv
```

The report contains product-wise demand forecasts, available inventory, replenishment quantities, and stock status.

The report can be opened using spreadsheet applications that support CSV files.

## 15. Error Handling

The application includes error handling for common situations, including:

- Missing CSV files.
- Invalid product IDs.
- File reading errors.
- Invalid user input.

A custom exception named `ProductNotFoundError` is used when a requested product cannot be found.

## 16. Limitations

- The application uses CSV files instead of a database.
- Forecasting is based on historical average daily demand.
- The forecast covers a fixed period of seven days.
- Demand adjustments use predefined percentage values.
- The application runs through a command-line interface.
- Forecast accuracy depends on the quality and availability of historical sales data.

## 17. Future Enhancements

The project can be extended with the following features:

- Database integration for storing product, sales, and inventory information.
- Advanced forecasting algorithms.
- Graphical dashboards for demand visualization.
- Automated inventory updates.
- Dynamic promotion and event adjustments.
- User authentication and role-based access.
- API integration for external applications.

## 18. Conclusion

The Demand Forecasting and Replenishment System demonstrates how Python programming concepts can be applied to a practical business problem.

The application combines product management, sales processing, inventory monitoring, demand forecasting, event-based demand adjustments, and replenishment report generation in a single CLI-based system.

The project also demonstrates modular programming, Object-Oriented Programming, decorators, closures, generators, exception handling, file processing, and unit testing.

It provides a foundation for developing more advanced demand forecasting and inventory management applications.

---

**Project Type:** Python CLI Application  
**Programming Language:** Python 3.10  
**Testing Framework:** pytest  
**Version Control:** Git and GitHub