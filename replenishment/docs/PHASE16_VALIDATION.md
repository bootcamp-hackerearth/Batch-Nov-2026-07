# Phase 16 — Capstone rule alignment (RET-CP-01)

Source: official capstone specification, F-01–F-10 and R-01–R-08,
pages 8–9 and algorithms on pages 15–16. Training delivery uses Flask,
MySQL and Python; Sprint 3 UI will follow HTML5/CSS3/Bootstrap 5/JavaScript.

- F-02: calendar-date lags, missing lags zero, previous four calendar weeks average,
  distinct promotion coverage of at least three days, holiday flags.
- F-03: seasonal reference multiplied by the four-week level ratio;
  fall back to 1 when the ratio cannot be computed. Future recursive inputs
  use previously predicted values, never actual holdout targets.
- F-04: category LightGBM training uses the last 104 weeks of observed targets.
  Final run models, features, UTC training timestamp and model-selection decision
  are written under the ignored Flask instance directory. New series with fewer
  than eight observed weeks are provisional. For series without annual history,
  moving-average fallback is retained where seasonal/ML comparison is unavailable.
- F-05/R-07: compare the same eight complete holdout weeks for both models.
  A category selects LightGBM only when its WAPE is strictly lower.
- F-06/F-08: 56-day forecast and variability windows, reorder trigger separate
  from full-horizon quantity, MOQ then case-pack rounding, three factual drivers.
  Short histories use available reported daily observations, not fabricated
  pre-launch days. Approval threshold and atomic purchase order workflow retained.
- R-08: without a master-data discontinuation flag, no observed sales week
  during the latest eight historical weeks is the inactivity proxy; such a series
  is excluded when forecasting. Recommendations require eight consecutive weeks
  in the latest completed run. New SKUs with no sales records at all need a
  separate launch/discontinuation signal before they can be safely distinguished.
- F-10: Sunday 02:00 and daily 06:00 IST schedules retained. Scheduled generation
  waits for previous-day committed sales and a completed current-week forecast,
  and skips if an active run exists. The POS/API daily feed remains an external
  prerequisite: a latest-day watermark does not prove every source row arrived.
  Manual historical demo runs are explicit and bypass the wall-clock gate.
  Production completion-before-05:30 and feed completeness need operational
  verification; no external POS connector is part of the demo.

Use a separate empty `replenishment_sprint3_final` database for the deterministic
demo. Do not reset existing development, order or approval history. Forecast
accuracy must be remeasured after these corrections; the previous 5.09% WAPE was
measured before the corrected baseline and is not a new claim.
