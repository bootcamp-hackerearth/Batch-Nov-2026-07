# B01 — Database schema alignment

**Task:** Backend preparation — schema reproducibility  
**Commit:** 3018c78  
**Git message:** fix: Aligned database schema and setup instructions  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Aligned SKU and store ORM definitions with MySQL schema and removed hardcoded USE replenishment_db directives from initial SQL scripts. Updated fresh-install instructions.

## 2. Why we did it

The SQL scripts were tied to one database name and could accidentally write to the main database during schema testing. The setup needed to match the ORM and be repeatable on another developer's computer.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `README.md` | Setup and project workflow documentation. |
| Modified | `app/models/sku.py` | SKU constraints, product metadata and lifecycle flag. |
| Modified | `app/models/store.py` | Store constraints and display metadata. |
| Modified | `sql/01_create_sku.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/02_create_store.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/03_create_sales_weekly.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/04_create_forecast.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/05_create_replenishment_rec.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/08_add_forecast_run_fk.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/08_create_promotion.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/09_create_holiday.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |
| Modified | `sql/10_create_sales_features.sql` | Initial MySQL schema script; uses selected database instead of a hardcoded database. |

## 4. Implementation and workflow

1. Create a separate empty test database with utf8mb4.
2. Select the intended schema from the MySQL client and execute the documented SQL scripts in order.
3. Check tables, column definitions and foreign/check constraints against the existing database.
4. After verifying the initial schema, stamp the Alembic baseline revision `2a0232e19995` (not an upgrade that creates all tables).
5. Check migration status and ORM/schema consistency. Restore normal DB_NAME after testing.

## 5. Technical concepts used

DDL vs ORM, foreign/check constraints, SQL script order, Alembic revision tracking, stamp vs upgrade, character sets.

## 6. Testing and validation

- 10 application tables plus alembic_version were listed in the new database.
- Column comparison returned no differences for the queried type/nullability/default/extra fields; foreign-key pairs matched.
- Check literal character set prefixes differed (cp850 vs utf8mb4), which led to recommending a UTF-8 MySQL client.
- `flask db check`: no new upgrade operations detected; 23 automated tests passed in the isolated schema.

## 7. Limitations and follow-up

Alembic check does not establish complete equality of all database details. Apply later migrations with db upgrade, do not rerun initial schema scripts on an existing database. Do not stamp an unverified schema.


## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 3018c78
git show 3018c78
```
