# W6D5 — Forecast accuracy report

**Task:** S3-T15 (CSS typography, positioning and variables)  
**Commit:** c932ba5  
**Git message:** Added forecast accuracy report and model comparison chart  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: The commit is verified from the terminal output supplied by the user. Functional scope and test results are recorded in the implementation conversation; the latest frontend source tree was not available for independent inspection.

## 1. What we did

Added the dedicated accuracy page with a category selector, actual WAPE reporting, model comparison chart and model-selection information.

## 2. Why we did it

Planners need to understand whether the selected forecasting model improves over the baseline. Showing actual API outputs makes the comparison transparent and avoids claiming an ML improvement without evidence.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Added | `app/static/js/accuracy.js` | Fetches categories and report; renders accuracy/chart states. |
| Added | `app/static/pages/accuracy.html` | Accuracy page structure. |
| Modified | `app/static/pages/forecasts.html` | Shared navigation link. |
| Modified | `app/static/pages/index.html` | Dashboard navigation link. |
| Modified | `app/web/routes.py` | Registers accuracy web page. |

## 4. Implementation and workflow

- Register the /accuracy page in Flask and link it in existing navigation.
- Fetch categories with GET /api/v1/categories.
- GET /api/v1/accuracy?category=... retrieves baseline_wape, model_wape, accepted, holdout_weeks, records_evaluated, selected_model and run_id when available.
- Present the values in a readable report/table and comparison chart. Missing ML WAPE must not be treated as zero.
- Category changes clear previous results; handle loading, missing input and failed requests.
- Keep accuracy category-scoped rather than applying the workspace store filter.

## 5. Technical concepts used

Dynamic select options, query encoding, async fetch, nullable API data, chart comparison, WAPE and scope of filters.

## 6. Testing and validation

Reported 11 checks passed: Electronics/Grocery/Personal Care reports, required category, selection changes, store independence, all themes, responsiveness, offline recovery, navigation and console/network. Example API: Grocery 5.4 baseline vs 3.4 model; Electronics 5.6 vs 3.9.

## 7. Limitations and follow-up

These are results from the synthetic dataset and a specific trained run. Store-specific accuracy is not supported by this category-level API. A run without ML metadata may display baseline only.

## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat c932ba5
git show c932ba5
```
