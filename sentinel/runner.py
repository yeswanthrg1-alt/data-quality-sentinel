import time
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

from .rules import QualityRule


@dataclass
class RuleResult:
    rule: QualityRule
    passed: bool
    failures: int
    duration_ms: float
    error: Optional[str] = None
    run_at: str = ""

    def __post_init__(self):
        if not self.run_at:
            self.run_at = datetime.utcnow().isoformat()


def run_rules(rules: List[QualityRule], connection_string: str) -> List[RuleResult]:
    try:
        import sqlalchemy
        engine = sqlalchemy.create_engine(connection_string)
    except ImportError:
        raise RuntimeError("sqlalchemy is required: pip install sqlalchemy")

    results = []
    with engine.connect() as conn:
        for rule in rules:
            start = time.time()
            try:
                result = conn.execute(sqlalchemy.text(rule.sql))
                row = result.fetchone()
                failures = int(row[0]) if row else 0
                passed = failures <= rule.threshold
                results.append(RuleResult(
                    rule=rule,
                    passed=passed,
                    failures=failures,
                    duration_ms=round((time.time() - start) * 1000, 2),
                ))
            except Exception as e:
                results.append(RuleResult(
                    rule=rule,
                    passed=False,
                    failures=-1,
                    duration_ms=round((time.time() - start) * 1000, 2),
                    error=str(e),
                ))
    return results


def run_rules_duckdb(rules: List[QualityRule], db_path: str = ":memory:") -> List[RuleResult]:
    """Lightweight runner using DuckDB — no server required."""
    try:
        import duckdb
    except ImportError:
        raise RuntimeError("duckdb is required: pip install duckdb")

    results = []
    con = duckdb.connect(db_path)

    for rule in rules:
        start = time.time()
        try:
            row = con.execute(rule.sql).fetchone()
            failures = int(row[0]) if row else 0
            passed = failures <= rule.threshold
            results.append(RuleResult(
                rule=rule,
                passed=passed,
                failures=failures,
                duration_ms=round((time.time() - start) * 1000, 2),
            ))
        except Exception as e:
            results.append(RuleResult(
                rule=rule,
                passed=False,
                failures=-1,
                duration_ms=round((time.time() - start) * 1000, 2),
                error=str(e),
            ))

    con.close()
    return results
