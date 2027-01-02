# E01 — Sales Management

## 1. Task Information

| Field | Details |
|---|---|
| Sprint | Sprint 3 |
| Task ID | E01 |
| Task Type | Project Extension |
| Module | Sales Management |
| Branch | dhanush_pod7_sprint3 |
| Implementation Commit | ec260d2 |
| Commit Message | Added sales management with CSV import and sales history |
| Status | Completed |

## 2. Objective

Implement a Sales Management module that allows users to import daily sales through CSV files and view historical daily and weekly sales through the frontend.

## 3. Purpose

Sales data is the primary input for demand forecasting. Providing a dedicated Sales Management interface allows users to import, inspect and filter historical sales without directly interacting with the database or using external API testing tools.

## 4. Files Added

| File | Responsibility |
|---|---|
| app/static/pages/sales.html | Provides the CSV upload form, sales history table, filters and pagination controls. |
| app/static/js/sales.js | Handles file validation, CSV uploads, API requests, sales history rendering, filtering and pagination. |

## 5. Files Modified

| File | Changes |
|---|---|
| app/api/sales_routes.py | Added daily and weekly sales history endpoints with filtering, validation and pagination. |
| app/web/routes.py | Added the /sales page route. |
| app/static/js/api.js | Added multipart file upload support and access to API error response data. |
| app/static/css/style.css | Added Sales Management styling and responsive table and pagination controls. |
| app/static/pages/index.html | Integrated Sales Management navigation. |
| app/static/pages/forecasts.html | Integrated Sales Management navigation. |
| app/static/pages/accuracy.html | Integrated Sales Management navigation. |
| app/static/pages/replenishment.html | Integrated Sales Management navigation. |

## 6. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/sales/import | Imports daily sales from a CSV file using the existing backend importer. |
| GET | /api/v1/sales/daily | Retrieves paginated daily sales history. |
| GET | /api/v1/sales/weekly | Retrieves paginated weekly sales history. |
| GET | /sales | Serves the Sales Management frontend page. |

### Supported Query Parameters

- search — Search by SKU ID or product name.
- store_id — Filter sales by store.
- start_date — Beginning of the date range.
- end_date — End of the date range.
- page — Requested page number.
- per_page — Number of records per page.

## 7. Implementation Workflow

### CSV Import

1. The user selects a CSV file.
2. JavaScript validates the file extension, size and content availability.
3. FormData packages the selected file.
4. The Fetch API sends the file to the existing sales import endpoint.
5. The backend validates CSV headers and individual sales records.
6. Valid daily sales are inserted or updated.
7. Weekly sales totals are recalculated from daily sales.
8. The frontend displays import results and rejection reasons.
9. Sales history is refreshed after a successful import.

### Sales History

1. The user selects daily or weekly sales.
2. JavaScript collects the search, store, date and pagination parameters.
3. The Fetch API requests the corresponding sales history endpoint.
4. Flask validates the query parameters.
5. SQLAlchemy retrieves sales records joined with SKU and store information.
6. Filtering, sorting and pagination are applied.
7. The API returns sales records and pagination metadata.
8. JavaScript renders the records and updates pagination controls.

## 8. Technical Concepts Used

| Concept | Application |
|---|---|
| HTML5 Forms | CSV file selection and sales history filters. |
| Bootstrap 5 | Responsive forms, tables, buttons and alerts. |
| CSS Media Queries | Mobile-friendly layout and pagination controls. |
| FormData | Packaging CSV files for multipart HTTP requests. |
| Fetch API | Communication between frontend and Flask backend. |
| Async/Await | Handling asynchronous uploads and data retrieval. |
| URLSearchParams | Constructing sales history query parameters. |
| SQLAlchemy Joins | Retrieving product and store names alongside sales records. |
| Server-side Pagination | Retrieving only the requested page of records. |
| Debouncing | Reducing unnecessary API requests during search input. |
| Request Versioning | Preventing outdated API responses from replacing newer results. |
| DOM Manipulation | Rendering sales records and validation messages safely. |
| Blob and Object URL | Generating a downloadable CSV template. |
| Database Transactions | Maintaining consistency between daily and weekly sales during imports. |

## 9. Business Rules and Validations

- CSV files must contain the required sales headers.
- Negative sales quantities are rejected.
- Unknown SKU and store IDs are rejected.
- Invalid sales values and dates are rejected.
- Repeated uploads update daily sales without duplicating records.
- Mixed valid and invalid rows are rejected without saving partial data.
- Weekly sales are aggregated using Monday as the week start.
- Invalid date ranges and pagination parameters are rejected.
- Sales history supports historical records independently of current SKU availability.
- CSV imports are not restricted by the selected workspace store.

## 10. Testing

| Test Category | Total | Passed | Failed |
|---|---:|---:|---:|
| Backend API Testing | 13 | 13 | 0 |
| Sales History Testing | 12 | 12 | 0 |
| CSV Import Testing | 12 | 12 | 0 |
| Responsive and Regression Testing | 14 | 14 | 0 |
| Existing Automated Tests | 61 | 61 | 0 |
| Total | 112 | 112 | 0 |

The existing automated test suite completed successfully in 24.46 seconds.

Testing covered sales retrieval, pagination, search, workspace filtering, date validation, CSV imports, duplicate prevention, weekly aggregation, responsive layouts, theme persistence, keyboard navigation and network failure recovery.

Existing Dashboard, Forecasting, Accuracy and Replenishment functionality was also verified.

## 11. Current Limitations

- The 5 MB CSV upload limit is enforced on the frontend only.
- Concurrent CSV imports have not been specifically tested.
- Dedicated automated tests for the new sales history endpoints have not yet been added.
- API requests do not currently have explicit network timeouts.

## 12. Outcome

The Sales Management module provides an integrated interface for importing daily sales and viewing daily and weekly sales history.

The module reuses the existing sales import backend and MySQL database without requiring database schema changes. All performed functional and regression tests passed.