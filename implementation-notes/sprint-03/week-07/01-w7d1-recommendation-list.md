# W7D1 — Replenishment recommendations list

**Task:** S3-T18 (Flexbox layouts)  
**Commit:** 22f08e7  
**Git message:** Added replenishment recommendations with status filters and drivers  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: The commit is verified from the terminal output supplied by the user. Functional scope and test results are recorded in the implementation conversation; the latest frontend source tree was not available for independent inspection.

## 1. What we did

Added a replenishment page that retrieves real recommendations, filters them by status and displays their explanation drivers.

## 2. Why we did it

A planner needs to see which products require orders, their quantities and values, and why the recommendation exists. The approval status must come from the backend, not the UI.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Added | `app/static/js/replenishment.js` | Recommendation list, filtering and drivers. |
| Added | `app/static/pages/replenishment.html` | List page, filters and table. |
| Modified | `app/static/pages/accuracy.html` | Replenishment navigation link. |
| Modified | `app/static/pages/index.html` | Replenishment navigation link. |
| Modified | `app/web/routes.py` | Registers /replenishment. |

## 4. Implementation and workflow

- Register /replenishment in the web Blueprint and add navigation from the Dashboard and Accuracy pages.
- Fetch recommendation JSON using GET /api/v1/recommendations?status=...; supported values are all, pending, approved, rejected and auto_approved.
- Fetch/store master data for human-readable product and store names where needed. Keep identifiers separate.
- Render order quantity, monetary value, status and expandable drivers. Display loading, empty and error states.
- Respect workspace store selection and allow updates/refresh. Adapt layout to the existing shared theme.

## 5. Technical concepts used

Flexbox, responsive table, data lookup, status filter, conditional rendering, expandable explanations and INR formatting.

## 6. Testing and validation

Initial API verification returned two existing recommendations (one approved, one auto-approved) and an empty pending list; browser screenshots were reviewed. The user committed the working page. No standalone numeric W7D1 checklist total was recorded.

## 7. Limitations and follow-up

This commit lists recommendations; decisions were added in W7D3. The forecasts navigation link was not present at this commit and was fixed in W7D2. Historical status may reflect a previous threshold configuration; do not recompute it in the browser.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 22f08e7
git show 22f08e7
```
