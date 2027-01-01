# W6D2 — Forecast run creation form

**Task:** S3-T06 (HTML forms and tables)  
**Commit:** Verify locally  
**Git message:** Verify exact subject locally  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Implemented scope and reported tests are known from the conversation. Exact commit details and file-change statuses must be confirmed from the local Git log.

## 1. What we did

Implemented the forecast page form and connected it to the asynchronous forecast run API. Added run-state display and polling so users can observe the execution progress.

## 2. Why we did it

An API request should be usable from the browser rather than requiring Postman or CMD. Forecasting takes time, so showing queued/running/completed/failed and preserving run details on refresh improves usability.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Involved — verify status | `app/static/pages/forecasts.html` | Forecast generation form and status area. |
| Involved — verify status | `app/static/js/forecasts.js` | Forecast submission and status polling; verify actual filename. |
| Involved — verify status | `app/static/js/api.js` | Shared REST request wrapper. |
| Involved — verify status | `app/web/routes.py` | Browser route for the forecasts page. |
| Involved — verify status | `app/static/pages/index.html` | Navigation to the forecasts page. |

## 4. Implementation and workflow

1. Open the forecasts page and enter the permitted horizon (8 weeks).
2. HTML form and JS validation reject empty or unsupported values.
3. POST /api/v1/forecasts/runs with JSON {horizon_weeks: 8}. A 202 response returns a run ID.
4. Poll GET /api/v1/forecasts/runs/{run_id}; update the progress state and forecast count.
5. Stop polling at terminal status and display actionable API errors. Restore saved run details on page refresh.

HTML form → JS validation → POST request → Flask pipeline → status polling → UI result.

## 5. Technical concepts used

HTML5 form validation, fetch(), JSON request body, async/await, polling, state persistence, HTTP 202 and 409.

## 6. Testing and validation

Reported W6D2.5: 8 checks passed — empty horizon, 7/9 rejection, refresh preserves run details, Dashboard/Forecast navigation, light/dark/system themes, mobile layout, console and Network requests.

## 7. Limitations and follow-up

The frontend cannot guarantee server concurrency safety. Polling reports the backend state, not a precise percentage complete. Exact filenames/statuses of this commit need local Git verification.

## 9. Confirm the Git reference

From the repository root, find the matching commit in:

```cmd
git log --reverse --format="%h %s" --name-status b945c8b..446ca41
```

Update the hash, exact subject and file-change statuses in this note after checking the local history.
