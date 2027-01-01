# W7D4 — Dashboard metrics and overview

**Task:** S3-T27 (Bootstrap 5: setup, grid and utilities)  
**Commit:** 5f2461a  
**Git message:** Added dashboard metrics and recommendation overview  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: The commit is verified from the terminal output supplied by the user. Functional scope and test results are recorded in the implementation conversation; the latest frontend source tree was not available for independent inspection.

## 1. What we did

Replaced the basic dashboard shell content with live key metrics, latest forecast status and recommendation overview.

## 2. Why we did it

The dashboard is the entry point for planners and reviewers. It should provide an accurate summary of business data without navigating to every separate module.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `app/static/css/style.css` | Dashboard card and responsive overview layout. |
| Added | `app/static/js/dashboard.js` | Fetches and renders dashboard metrics. |
| Modified | `app/static/pages/index.html` | Dashboard markup and metric containers. |

## 4. Implementation and workflow

- Fetch the real summary from GET /api/v1/dashboard/summary.
- Render counts for SKU, stores, sales and forecast runs, latest run information and recommendation status breakdown using reusable cards and a responsive layout.
- Use loading, success/empty/error states so unavailable data is not displayed as fabricated zero.
- Keep shared theme/sidebar/workspace store behavior; distinguish global metrics from any store-specific context.
- Update the overview from API data rather than sample wireframe numbers.

## 5. Technical concepts used

Bootstrap grid and cards, fetch/async handling, count aggregation, date/status presentation, responsive layout and visual hierarchy.

## 6. Testing and validation

All 12 reported W7D4 dashboard tests passed. Example API snapshot: 11 SKUs, 6 stores, 8,200 weekly rows, 56 daily rows, 6 completed runs, latest forecast count 400, 4 recommendations (2 approved, 1 rejected, 1 auto-approved). Those are sample test data at the time, not permanent values.

## 7. Limitations and follow-up

The summary API returns global counts; changing workspace store does not automatically make those global metrics store-specific. No stock-out rate, savings or other business KPI should be invented without corresponding data.


## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 5f2461a
git show 5f2461a
```
