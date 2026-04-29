import json
from datetime import datetime
from typing import List
from .runner import RuleResult


def generate_report(results: List[RuleResult], dataset_name: str = "dataset") -> str:
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    passed = [r for r in results if r.passed]
    failed = [r for r in results if not r.passed]
    errors = [r for r in results if r.error]

    pass_rate = len(passed) / len(results) * 100 if results else 0

    lines = [
        f"# Data Quality Report — `{dataset_name}`",
        f"**Generated:** {now}  |  **Tool:** data-quality-sentinel\n",
        "## Summary",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Total rules | {len(results)} |",
        f"| Passed | {len(passed)} ✅ |",
        f"| Failed | {len(failed)} ❌ |",
        f"| Errors | {len(errors)} ⚠️ |",
        f"| Pass rate | {pass_rate:.1f}% |",
        f"| Total duration | {sum(r.duration_ms for r in results):.0f}ms |",
        "",
    ]

    if failed:
        lines += [
            "## ❌ Failed Rules",
            "| Rule | Table | Severity | Failures | Duration |",
            "|---|---|---|---|---|",
        ]
        for r in sorted(failed, key=lambda x: x.rule.severity):
            err = f" — `{r.error}`" if r.error else ""
            lines.append(
                f"| {r.rule.name} | `{r.rule.table}` | {r.rule.severity} "
                f"| {r.failures}{err} | {r.duration_ms}ms |"
            )
        lines.append("")

    lines += [
        "## All Rules",
        "| Status | Rule | Table | Column | Type | Duration |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        status = "✅" if r.passed else "❌"
        col = f"`{r.rule.column}`" if r.rule.column else "—"
        lines.append(
            f"| {status} | {r.rule.name} | `{r.rule.table}` | {col} "
            f"| {r.rule.rule_type} | {r.duration_ms}ms |"
        )

    return "\n".join(lines)


def to_json(results: List[RuleResult]) -> str:
    return json.dumps([
        {
            "rule": r.rule.name,
            "table": r.rule.table,
            "column": r.rule.column,
            "type": r.rule.rule_type,
            "severity": r.rule.severity,
            "passed": r.passed,
            "failures": r.failures,
            "duration_ms": r.duration_ms,
            "error": r.error,
            "run_at": r.run_at,
        }
        for r in results
    ], indent=2)
