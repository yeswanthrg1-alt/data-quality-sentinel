# data-quality-sentinel

Lightweight SQL-based data quality rule engine. Define rules in YAML → run against any database → get pass/fail results with a markdown report. No heavy frameworks required.

Built by someone who spent years writing data validation scripts at a financial firm — this is the tool that should have existed.

## Features

- YAML rule definitions: not_null, unique, range, referential integrity, freshness, completeness
- Runs against any SQLAlchemy-compatible database (Postgres, Redshift, Snowflake, SQLite)
- Embedded DuckDB mode for local testing — no database server required
- Output: rich terminal table, Markdown report, JSON
- Exit code 1 on failure — CI/CD friendly

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Run against DuckDB (local testing)
python -m sentinel.cli rules/financial_rules.yml --duckdb

# Run against Redshift/Postgres
export DATABASE_URL=postgresql://user:pass@host:5432/db
python -m sentinel.cli rules/financial_rules.yml --output markdown --save report.md

# Fail CI pipeline on rule failure
python -m sentinel.cli rules/rules.yml --db $DATABASE_URL --fail-on-error
```

## Rule Definition

```yaml
rules:
  - name: transactions_no_null_amount
    table: transactions
    column: amount
    type: not_null
    sql: SELECT COUNT(*) as failures FROM transactions WHERE amount IS NULL
    threshold: 0
    severity: ERROR
    description: Transaction amounts must never be null
    tags: [financial, critical]
```

## Supported Rule Types

| Type | Description |
|---|---|
| `not_null` | Column must have no nulls |
| `unique` | Column values must be unique |
| `range` | Values within expected numeric range |
| `referential` | Foreign key integrity check |
| `freshness` | Data arrived within expected window |
| `completeness` | Column populated above threshold % |

## Stack

- `duckdb` — embedded SQL engine for local runs
- `sqlalchemy` — database connectivity
- `pyyaml` — rule configuration
- `rich` — terminal output
- `click` — CLI
