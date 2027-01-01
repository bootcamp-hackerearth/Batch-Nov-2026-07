# B09 — Test isolation and updated API documentation

**Task:** Backend correction — testing and documentation  
**Commit:** b945c8b  
**Git message:** test: Improved test isolation and updated API documentation  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Added an automatic acceptance-test database guard, improved decision test setup/cleanup and updated the project README, API reference, Postman guide and collection for the expanded backend.

## 2. Why we did it

Acceptance tests insert and modify records; running against the actual application database could corrupt project data. Updated API contracts are needed so frontend work and review demos use accurate workflows.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `API_README.md` | API contract and examples. |
| Modified | `README.md` | Setup and project workflow documentation. |
| Modified | `postman/API_TESTING_GUIDE.md` | Instructions for exercising the API collection. |
| Modified | `postman/Sprint_2_Replenishment_API_Testing.postman_collection.json` | Request definitions and API test scenarios. |
| Added | `tests/acceptance/conftest.py` | Autouse safeguard that restricts acceptance tests to the test database. |
| Modified | `tests/acceptance/test_recommendation_decision.py` | Automated tests for recommendation decision. |

## 4. Implementation and workflow

- An autouse fixture in tests/acceptance/conftest.py creates app configuration, parses the effective SQLAlchemy URL and fails unless its database is replenishment_schema_test.
- Decision tests manage their own master records and recommendation fixtures rather than relying on a prior test's execution order.
- Document setup, migrations, model selection, replenishment, inventory, scheduler, lookup and dashboard endpoints.
- Retain the existing Postman collection file name for continuity; the expanded collection has 8 folders and 87 request entries (verified from the JSON).

## 5. Technical concepts used

Pytest fixtures and autouse, test isolation, test data cleanup, regression suite, API contract, Postman JSON validation.

## 6. Testing and validation

- Acceptance decision tests: 2 passed on test DB; 2 intentional setup errors on main DB (guard working).
- Full suite: 61 passed in 31.58 seconds in the recorded run.
- 9 read-only page/API smoke requests returned 200; migration head 9b46d89854a5 and no new upgrade operations detected.
- Postman JSON parsing succeeded; git diff --check clean except CRLF line-ending warning.

## 7. Limitations and follow-up

JSON validity is not proof that every Postman request was run; the complete collection execution was not established. The guard covers acceptance tests in that directory, not arbitrary manual scripts or browser requests. Always set the test DB explicitly during write tests.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat b945c8b
git show b945c8b
```
