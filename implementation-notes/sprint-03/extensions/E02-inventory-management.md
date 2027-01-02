# E02 — Inventory Management

## 1. Task Information

## 1. Task Information

| Field | Details |
|---|---|
| Sprint | Sprint 3 |
| Task ID | E02 |
| Task Type | Project Extension |
| Module | Inventory Management |
| Branch | dhanush_pod7_sprint3 |
| Implementation Commit | fcfade6 |
| Commit Message | Added inventory management with stock updates and filtering |
| Status | Completed |

## 2. Objective

Implement an Inventory Management page that allows users to view, search, filter, create and update inventory stock records for individual SKU and store combinations.

## 3. Purpose

Inventory information is essential for generating accurate replenishment recommendations. The system needs to know the available stock and incoming stock before determining whether additional products should be ordered.

The Inventory Management module provides a user interface for maintaining this information without directly interacting with the database or manually calling APIs.

## 4. Files Created

| File | Responsibility |
|---|---|
| `app/static/pages/inventory.html` | Inventory page structure, summary cards, stock update form, search controls and records table. |
| `app/static/js/inventory.js` | API integration, form validation, stock position calculation, filtering, pagination and dynamic rendering. |

## 5. Files Modified

| File | Changes |
|---|---|
| `app/api/inventory_routes.py` | Added inventory records retrieval with search, filtering, pagination and aggregate summaries. |
| `app/web/routes.py` | Added the `/inventory` page route. |
| `app/static/css/style.css` | Added inventory-specific styling and responsive layouts. |
| `app/static/pages/index.html` | Enabled Inventory navigation. |
| `app/static/pages/sales.html` | Enabled Inventory navigation. |
| `app/static/pages/forecasts.html` | Enabled Inventory navigation. |
| `app/static/pages/accuracy.html` | Enabled Inventory navigation. |
| `app/static/pages/replenishment.html` | Enabled Inventory navigation. |

## 6. Features Implemented

- Inventory summary cards.
- Total inventory record count.
- Total on-hand quantity.
- Total on-order quantity.
- Total stock position.
- SKU and store selection.
- Creation and updating of inventory records.
- Real-time stock position preview.
- Confirmation before saving inventory.
- Editing existing inventory records.
- Search by SKU ID or product name.
- Workspace-based store filtering.
- Server-side pagination.
- Configurable records per page.
- Loading, success, error and empty states.
- Responsive design.
- Light and dark theme support.

## 7. API Integration

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/inventory/records` | Retrieve inventory records, summaries and pagination information. |
| GET | `/api/v1/inventory` | Retrieve inventory using the existing API. |
| PUT | `/api/v1/inventory` | Create or update inventory quantities. |
| GET | `/api/v1/skus` | Retrieve active SKU information. |
| GET | `/api/v1/stores` | Retrieve available stores. |

### Inventory Records Query Parameters

| Parameter | Purpose |
|---|---|
| `search` | Search by SKU ID or product name. |
| `store_id` | Filter records by store. |
| `page` | Specify the requested page. |
| `per_page` | Specify the number of records per page. |

The default page size is 20, and the API supports a maximum page size of 100.

## 8. Implementation Workflow

### Viewing Inventory

1. The user opens the Inventory Management page.
2. JavaScript retrieves SKU and store information.
3. The inventory records API retrieves the requested inventory records.
4. SQLAlchemy joins inventory records with SKU and store information.
5. The backend calculates summary totals and applies pagination.
6. JavaScript renders the summary cards and inventory table.

### Creating or Updating Inventory

1. The user selects a SKU and store.
2. The user enters on-hand and on-order quantities.
3. JavaScript validates the entered quantities.
4. The stock position preview is calculated.
5. The user confirms the inventory update.
6. A PUT request sends the inventory information to Flask.
7. The backend validates and saves the inventory record.
8. The frontend refreshes the inventory table and summary cards.

### Searching and Filtering

1. The user enters a SKU ID or product name.
2. A debounce delay reduces unnecessary API requests.
3. The selected workspace store is included in the API request.
4. The backend filters the matching inventory records.
5. Summary totals and the inventory table are updated.

## 9. Technical Concepts Used

### Composite Primary Key

The inventory table identifies each record using a combination of `sku_id` and `store_id`.

This allows the same product to have different inventory quantities at different stores.

### Stock Position

Stock position represents the sum of available stock and incoming stock.

`Stock Position = On-hand Quantity + On-order Quantity`

For example, if on-hand quantity is 100 and on-order quantity is 50, the stock position is 150.

### PUT Request

The PUT API creates an inventory record when the SKU-store combination does not exist and updates the existing record when it already exists.

The submitted quantities replace the existing quantities rather than being added to them.

### SQLAlchemy Joins

Inventory records are joined with SKU and store tables to display product names, categories and store names without duplicating master data.

### Aggregate Functions

SQL aggregate functions calculate the total record count, on-hand quantity and on-order quantity.

The summary calculations are performed before pagination so that totals represent all matching records rather than only the current page.

### Server-Side Pagination

The backend retrieves a limited number of records for each page. This reduces the amount of data transferred to the frontend.

### Debouncing

A 300-millisecond debounce delay is used for inventory search to avoid sending an API request for every individual keystroke.

### Input Validation

Inventory quantities must be non-negative integers within the supported database integer range.

Validation is performed on both the frontend and backend.

### Safe DOM Rendering

Dynamic inventory values are rendered using JavaScript DOM methods and `textContent` to prevent user-provided values from being interpreted as HTML.

### Request Version Tracking

Request version tracking prevents outdated API responses from overwriting newer search or filter results.

### Workspace Store Selection

The inventory page integrates with the shared workspace store selection.

When a specific store is selected, inventory records are filtered by that store and the inventory form's store selection is restricted to it.

## 10. Testing and Validation

| Test scenario | Result |
|---|---|
| Inventory records retrieval | Passed |
| Creation of a new inventory record | Passed |
| Updating an existing inventory record | Passed |
| Inventory summary calculations | Passed |
| SKU ID search | Passed |
| Product name search | Passed |
| No matching records | Passed |
| Clearing search filters | Passed |
| Workspace store filtering | Passed |
| Records-per-page selection | Passed |
| Required field validation | Passed |
| Negative quantity validation | Passed |
| Decimal quantity validation | Passed |
| Maximum quantity validation | Passed |
| Stock position preview | Passed |
| Cancellation of inventory update | Passed |
| Server-side pagination | Passed |
| Desktop responsiveness | Passed |
| Tablet responsiveness | Passed |
| Mobile responsiveness | Passed |
| Small mobile responsiveness | Passed |
| Dark theme | Passed |
| Theme persistence | Passed |
| Keyboard navigation | Passed |
| Page navigation | Passed |
| Browser console verification | Passed |
| Existing automated test suite | 61 passed |

Automated test command:

`python -m pytest tests -q`

Execution time: 30.94 seconds.

## 11. Current Limitations

- Inventory updates are performed manually through the form.
- Concurrent inventory updates do not have conflict detection.
- Inventory quantity changes do not maintain a separate historical audit trail.
- API requests do not have an explicit client-side timeout.
- Inventory management currently operates on individual SKU-store combinations rather than bulk inventory uploads.

## 12. Outcome

The Inventory Management module provides a functional interface for viewing and maintaining stock information.

The module integrates with the existing Flask backend, MySQL database, shared navigation, workspace selection and theme functionality.

Existing inventory APIs remain compatible, and no additional database migration or external dependency is required.

All 61 existing automated tests passed successfully after implementation.