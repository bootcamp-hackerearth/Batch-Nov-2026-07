# W6D3 — Forecast results and demand chart

**Task:** S3-T09 (Accessibility and HTML review)  
**Commit:** Verify locally  
**Git message:** Verify exact subject locally  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Implemented scope and reported tests are known from the conversation. Exact commit details and file-change statuses must be confirmed from the local Git log.

## 1. What we did

Implemented the forecast retrieval section with product and store selection, real eight-week forecast results and a demand chart. Kept the common workspace store selection synchronized.

## 2. Why we did it

Forecast creation alone is not useful unless planners can retrieve predictions for a selected SKU and store. A table communicates exact values and a chart helps visualize the trend.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Involved — verify status | `app/static/pages/forecasts.html` | Selection controls and forecast results section. |
| Involved — verify status | `app/static/js/forecast-results.js` | Fetches and renders forecast data; file exists in later commit. |
| Involved — verify status | `app/static/js/layout.js` | Shared store selection behavior. |
| Involved — verify status | `app/static/css/style.css` | Shared accessible and responsive presentation. |

## 4. Implementation and workflow

- Fetch SKU/store lookup data; show product names with their identifiers as appropriate.
- Require a concrete SKU and store; synchronize with the global workspace selector.
- GET /api/v1/forecasts?sku_id=...&store_id=... returns ordered weekly records containing model, units, week_start and provisional.
- Render the numeric results in a table and chart, with empty/loading/error handling. Clear or replace stale results when selection changes.
- Preserve navigation and keyboard-accessible page structure.

## 5. Technical concepts used

GET query parameters, DOM updates, data-driven chart, accessible form labels, skip link, empty state and responsive presentation.

## 6. Testing and validation

Reported W6D3.6: 8 checks passed — required fields, different SKU/store results, global store sync, 3 theme modes, responsiveness, offline recovery, console/network and sidebar/skip link.

## 7. Limitations and follow-up

A forecast is a prediction, not actual sales. Model selection and provisional flags are backend results. Exact commit hash/subject and changed-file list need local verification; the known parent of W6D4 is ca331c9 but that alone does not prove which task its commit represents.


## 9. Confirm the Git reference

From the repository root, find the matching commit in:

```cmd
git log --reverse --format="%h %s" --name-status b945c8b..446ca41
```

Update the hash, exact subject and file-change statuses in this note after checking the local history.
