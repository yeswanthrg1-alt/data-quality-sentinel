import yaml
from dataclasses import dataclass, field
from typing import List, Optional, Any
from pathlib import Path


@dataclass
class QualityRule:
    name: str
    table: str
    column: Optional[str]
    rule_type: str
    sql: str
    threshold: float = 0.0
    severity: str = "ERROR"
    description: str = ""
    tags: List[str] = field(default_factory=list)


def load_rules(path: str) -> List[QualityRule]:
    with open(path) as f:
        data = yaml.safe_load(f)

    rules = []
    for r in data.get("rules", []):
        rules.append(QualityRule(
            name=r["name"],
            table=r["table"],
            column=r.get("column"),
            rule_type=r["type"],
            sql=r["sql"],
            threshold=float(r.get("threshold", 0.0)),
            severity=r.get("severity", "ERROR").upper(),
            description=r.get("description", ""),
            tags=r.get("tags", []),
        ))
    return rules


def generate_rule_sql(table: str, column: str, rule_type: str, threshold: float = 0.0) -> str:
    templates = {
        "not_null": f"SELECT COUNT(*) as failures FROM {table} WHERE {column} IS NULL",
        "unique": f"SELECT COUNT(*) - COUNT(DISTINCT {column}) as failures FROM {table}",
        "range": f"SELECT COUNT(*) as failures FROM {table} WHERE {column} < 0",
        "referential": f"-- Add custom SQL for referential integrity check",
        "freshness": f"SELECT CASE WHEN MAX({column}) < DATEADD(hour, -24, CURRENT_TIMESTAMP) THEN 1 ELSE 0 END as failures FROM {table}",
        "completeness": (
            f"SELECT CASE WHEN (COUNT(*) - COUNT({column})) * 1.0 / NULLIF(COUNT(*), 0) > {threshold} "
            f"THEN 1 ELSE 0 END as failures FROM {table}"
        ),
    }
    return templates.get(rule_type, f"-- Unknown rule type: {rule_type}")
