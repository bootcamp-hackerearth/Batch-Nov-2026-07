# B01 — Centralized configuration

**Task:** Backend preparation — configuration  
**Commit:** 5aa476a  
**Git message:** feat: Added centralized configuration and environment template  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Centralized database settings and business parameters in Flask's configuration class and provided a safe environment template.

## 2. Why we did it

Hardcoded credentials and business constants make setup across team members difficult. A shared template lets each developer use their own database and credentials without placing real secrets in version control.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Added | `.env.example` | Shareable configuration template; no real secrets. |
| Modified | `app/config.py` | Environment-driven database and business settings. |

## 4. Implementation and workflow

- Read environment variables using `os.getenv`; the app loads its local .env using python-dotenv.
- Build the SQLAlchemy MySQL URI from individual settings or use an explicit DATABASE_URL override. Encode the password with quote_plus.
- Keep default business settings: 8-week forecast horizon, service-level Z = 1.65, approval threshold ₹50,000, minimum history 8 weeks and Asia/Kolkata timezone.
- Keep the actual .env local. Use the .env.example as a template.

## 5. Technical concepts used

Environment variables, connection URI, configuration class, sensible defaults, secret hygiene.

## 6. Testing and validation

Verified the application could target `replenishment_schema_test` by setting DB_NAME in CMD, then return to `replenishment_db` by clearing the override.

## 7. Limitations and follow-up

DATABASE_URL takes precedence over DB_NAME. Always inspect the effective database before migrations or writes. Environment overrides apply to the running process, so restart the server when switching databases.


## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 5aa476a
git show 5aa476a
```
