# E03 — Recommendation Generation

## 1. Task Information

| Field | Details |
|---|---|
| Sprint | Sprint 3 |
| Task ID | E03 |
| Task Type | Project Extension |
| Module | Replenishment |
| Branch | dhanush_pod7_sprint3 |
| Implementation Commit | 29bed95 |
| Commit Message | Added recommendation generation from inventory with duplicate prevention |
| Status | Completed |

## 2. Objective

Implement recommendation generation through the Replenishment page using saved inventory, existing forecast results and replenishment business rules.

Prevent duplicate active recommendations and integrate manual recommendation generation with the existing automated scheduler.

## 3. Purpose

Previously, recommendation generation was available through the backend API and scheduler, but users could not directly generate recommendations through the frontend.

This extension allows users to select a product and store, view available inventory, generate replenishment recommendations and review the generated results without manually entering inventory quantities.

## 4. Files Created

| File | Purpose |
|---|---|
| app/static/js/recommendation-generation.js | Handles generation form, inventory preview, validation, API requests and result messages. |

## 5. Files Modified

| File | Changes |
|---|---|
| app/api/forecast_routes.py | Extended generation API to support saved inventory and duplicate conflict responses. |
| app/services/replenishment.py | Integrated saved inventory retrieval, stock validation, transaction handling and duplicate prevention. |
| app/scheduler/jobs.py | Updated scheduled generation to use the shared saved inventory workflow. |
| app/static/pages/replenishment.html | Added recommendation generation form and inventory preview. |
| app/static/css/style.css | Added responsive generation form and inventory preview styling. |
| app/static/js/replenishment.js | Integrated automatic recommendation table refresh after generation. |
| tests/acceptance/test_replenishment_pipeline.py | Added saved inventory, duplicate prevention and concurrent generation tests. |

## 6. Features Implemented

### 6.1 Recommendation Generation Form

- Product and store selection using backend lookup APIs.
- Required field validation.
- Integration with the global workspace store selection.
- Generate and Reset buttons.
- Confirmation before recommendation generation.
- Loading indicators and temporary control disabling during submission.

### 6.2 Inventory Preview

Displays the following information for the selected product and store:

- On-hand quantity.
- On-order quantity.
- Total stock position.
- Last inventory update.
- Refresh stock option.

Generation is disabled when the selected combination does not have a valid inventory record.

### 6.3 Saved Inventory Integration

The backend retrieves the saved inventory record when stock quantities are omitted from the generation request.

Existing API clients can continue supplying both on-hand and on-order quantities explicitly.

The backend uses the inventory available during generation rather than relying on the frontend preview.

### 6.4 Replenishment Business Rules

The existing replenishment calculation is preserved.

The calculation considers:

- Eight-week forecast demand.
- Average daily demand.
- Daily sales standard deviation.
- Lead time.
- Safety stock.
- Reorder point.
- Current stock position.
- Minimum order quantity.
- Case pack rounding.
- Product unit cost.

Recommendations are generated only when replenishment is required.

### 6.5 Duplicate Prevention

An active recommendation prevents another recommendation from being generated for the same product and store.

Active statuses:

- pending
- approved
- auto_approved

Rejected recommendations do not prevent regeneration.

Database row locking is used to protect the generation workflow against concurrent requests.

### 6.6 Approval Integration

The existing approval threshold of ₹50,000 is preserved.

- Order value up to ₹50,000: Auto-approved.
- Order value above ₹50,000: Pending approval.

Pending recommendations can be approved or rejected through the existing decision workflow.

### 6.7 Automatic Table Refresh

After successful generation:

- The recommendation table refreshes automatically.
- The generated recommendation is located using its recommendation ID.
- Recommendation summary values are updated.
- Drivers and applicable approval actions are displayed.

### 6.8 Scheduler Integration

The automated replenishment scheduler uses the same generation service and saved inventory workflow.

Duplicate conflicts are handled as skipped generation attempts.

Existing scheduler freshness checks are preserved.

## 7. API Integration

### POST /api/v1/recommendations/generate

Generate a recommendation using saved inventory.

Request:

```json
{
    "sku_id": "ML-SKU001",
    "store_id": "ML-STORE001"
}
```

The backend retrieves the saved on-hand and on-order quantities.

Legacy requests containing both stock quantities remain supported.

### Response Status Codes

| Status Code | Description |
|---|---|
| 201 | Recommendation generated successfully |
| 200 | Replenishment is not required |
| 400 | Invalid request or business validation failure |
| 404 | Required record not found |
| 409 | Active recommendation already exists |
| 500 | Database operation failed |

Successful generation responses include recommendation details, stock quantities, stock position and inventory source.

Duplicate conflict responses include the existing recommendation ID and status.

### Supporting APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/v1/skus | Retrieve available products |
| GET | /api/v1/stores | Retrieve stores |
| GET | /api/v1/inventory | Retrieve saved inventory |
| GET | /api/v1/recommendations | Refresh recommendation results |
| POST | /api/v1/recommendations/{rec_id}/decision | Approve or reject pending recommendations |

## 8. Application Workflow

```text
Select Product and Store
          |
          v
Retrieve Saved Inventory
          |
          v
Display Inventory Preview
          |
          v
Confirm Recommendation Generation
          |
          v
POST Recommendation Generation API
          |
          v
Validate Product and Store
          |
          v
Acquire Database Lock
          |
          v
Check Active Recommendations
          |
          v
Retrieve Saved Inventory and Forecast
          |
          v
Calculate Replenishment Requirement
          |
          v
Apply Order Quantity and Approval Rules
          |
          v
Save Recommendation
          |
          v
Display Result and Refresh Table
```

If an active recommendation exists, generation stops with a conflict response.

If inventory is sufficient, the backend returns a no-replenishment response without creating a recommendation.

## 9. Technical Concepts Used

| Concept | Application |
|---|---|
| HTML5 form validation | Validates required product and store selections. |
| Bootstrap 5 | Provides responsive forms, buttons and alert messages. |
| CSS media queries | Supports desktop, tablet and mobile layouts. |
| Fetch API | Communicates with backend endpoints through the shared API utility. |
| Async/Await | Handles asynchronous inventory and generation requests. |
| Promise.all | Retrieves product and store lookup data concurrently. |
| Custom events | Triggers recommendation table refresh. |
| Request version tracking | Prevents outdated inventory responses from replacing current selections. |
| SQLAlchemy | Retrieves and persists database records. |
| Database transactions | Maintains consistency during recommendation generation. |
| Row-level locking | Prevents concurrent duplicate recommendation generation. |
| Exception handling | Handles validation failures, conflicts and database errors. |
| Pytest | Verifies backend functionality and regression behaviour. |

## 10. Testing and Validation

### 10.1 Manual Functional Testing

| Test | Description | Result |
|---|---|---|
| 1 | Reset generation form | Passed |
| 2 | Required selection validation | Passed |
| 3 | Missing inventory handling | Passed |
| 4 | Saved inventory preview | Passed |
| 5 | Inventory refresh | Passed |
| 6 | Workspace store synchronization | Passed |
| 7 | All Stores selection | Passed |
| 8 | Generation cancellation | Passed |
| 9 | Successful recommendation generation | Passed |
| 10 | Automatic recommendation table refresh | Passed |
| 11 | Duplicate recommendation prevention | Passed |
| 12 | Recommendation rejection | Passed |
| 13 | Regeneration after rejection | Passed |
| 14 | Sufficient stock handling | Passed |
| 15 | Generation after inventory update | Passed |
| 16 | Auto-approved recommendation generation | Passed |
| 17 | Auto-approved duplicate prevention | Passed |

### 10.2 Recommendation Calculation Validation

Temporary test data was created using eight weekly forecasts and 56 days of daily sales history.

| Scenario | Order Quantity | Order Value | Result |
|---|---:|---:|---|
| Stock position of 15 units | 558 | ₹55,800 | Pending |
| Stock position of 1,000 units | Not required | Not applicable | No recommendation |
| Stock position of 50 units | 522 | ₹52,200 | Pending |
| Stock position of 50 units with ₹50 unit cost | 522 | ₹26,100 | Auto-approved |

### 10.3 Responsive and Accessibility Testing

| Test | Description | Result |
|---|---|---|
| 18 | Desktop layout — 1440 × 900 | Passed |
| 19 | Tablet layout — 768 × 1024 | Passed |
| 20 | Mobile form layout — 390 × 844 | Passed |
| 21 | Mobile inventory preview and messages | Passed |
| 22 | Small mobile layout — 320 × 568 | Passed |
| 23 | Dark theme readability | Passed |
| 24 | Theme persistence | Passed |
| 25 | Keyboard navigation and focus indicators | Passed |
| 26 | Browser console verification | Passed |

### 10.4 Automated Testing

Ten additional acceptance test cases were introduced.

- Generation using saved inventory.
- Missing saved inventory.
- Sufficient saved inventory.
- Duplicate pending recommendation.
- Duplicate approved recommendation.
- Duplicate auto-approved recommendation.
- Generation after rejection.
- Partial stock request validation.
- Duplicate prevention across generation methods.
- Concurrent recommendation generation.

Regression command:

```cmd
python -m pytest tests -v
```

| Metric | Result |
|---|---|
| Total automated tests | 71 |
| Passed | 71 |
| Failed | 0 |
| Execution time | 33.89 seconds |
| Manual tests passed | 26 |

### 10.5 Test Data Cleanup

All temporary E03 records were removed after manual testing.

| Record Type | Removed |
|---|---:|
| Recommendations | 4 |
| Approval records | 3 |
| Forecast records | 8 |
| Daily sales records | 56 |
| Inventory records | 1 |
| Forecast runs | 1 |
| Product | 1 |
| Store | 1 |

The original inventory record and daily sales count were verified after cleanup.

The temporary test script was deleted and excluded from Git.

## 11. Current Limitations

- Duplicate prevention uses SKU-level locking, which can serialize generation requests for the same product across different stores.
- Duplicate protection depends on callers using the shared generation service.
- Existing historical duplicate recommendations are not modified.
- The inventory preview retrieves records through the existing inventory API and filters the selected combination on the frontend.
- Inventory preview values may change before generation. The backend retrieves the actual saved inventory during generation.
- Concurrent generation was verified using two simultaneous requests; large-scale concurrency testing was not performed.
- Approved and auto-approved recommendations remain active until a purchase order lifecycle is implemented.
- Manual generation does not enforce the same freshness checks as scheduled generation.
- Scheduler freshness checks are not repeated inside the generation transaction.

Purchase order lifecycle integration will be addressed in E05.

## 12. Outcome

Recommendation generation is successfully integrated with the Replenishment page, saved inventory, forecast data and existing approval workflow.

Duplicate prevention, automatic table refresh, responsive design and scheduler integration have been implemented and validated.

All 26 manual tests and 71 automated tests passed successfully.

E03 is completed.