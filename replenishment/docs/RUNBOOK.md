# Runbook

On-call owner: _fill in a name_

## Start
1. `flask --app app db upgrade`
2. `flask --app app run` (dashboard: http://127.0.0.1:5000/dashboard)
3. In a second terminal: `python -m app.jobs.scheduler`

## Demo
1. `python -m scripts.make_sample`, then `python -m scripts.load_sample`
2. `python -m scripts.create_user planner1 planner`
3. `python -m scripts.create_user manager1 category_manager`
4. `python -m app.jobs.scheduler --once forecast`
5. Log in to the dashboard as manager1; approve one item and reject another.

## Alerts (read from logs; nothing sends them automatically)
| Log message | Action |
|---|---|
| weekly forecast job failed | Read the traceback in `logs/jobs.log`, fix, rerun `--once forecast` |
| another forecast run is in progress | If no job is running, set that `forecast_run` row to `failed` |
| daily recommendation job failed | Fix, rerun `--once recommend` |
| no inventory for SKU at store | Load the inventory row, rerun `--once recommend` |
| unhandled error id=... | Search the Flask log for that request ID |

## Backup
`mysqldump replen > replen_backup.sql`; restore with `mysql replen < replen_backup.sql`. Recovery objectives are not yet agreed.
