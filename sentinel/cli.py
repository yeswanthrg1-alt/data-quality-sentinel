import click
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from .rules import load_rules
from .runner import run_rules, run_rules_duckdb
from .reporter import generate_report, to_json

console = Console()


@click.command()
@click.argument("rules_file", type=click.Path(exists=True))
@click.option("--db", envvar="DATABASE_URL", help="SQLAlchemy connection string (or DuckDB path)")
@click.option("--duckdb", "use_duckdb", is_flag=True, help="Use DuckDB (no server needed)")
@click.option("--output", "-o", type=click.Choice(["table", "markdown", "json"]), default="table", show_default=True)
@click.option("--save", type=click.Path(), help="Save report to file")
@click.option("--fail-on-error", is_flag=True, help="Exit with code 1 if any rule fails")
def main(rules_file, db, use_duckdb, output, save, fail_on_error):
    """Run data quality rules against a database.

    Examples:\n
      python -m sentinel.cli rules/financial_rules.yml --duckdb\n
      python -m sentinel.cli rules/rules.yml --db postgresql://user:pass@host/db\n
      python -m sentinel.cli rules/rules.yml --db sqlite:///data.db --output markdown --save report.md
    """
    console.print(Panel("[bold cyan]data-quality-sentinel[/bold cyan]\nLoading rules...", expand=False))

    rules = load_rules(rules_file)
    console.print(f"[green]Loaded {len(rules)} rules[/green]")

    if use_duckdb:
        db_path = db or ":memory:"
        console.print(f"[cyan]Running against DuckDB: {db_path}[/cyan]")
        results = run_rules_duckdb(rules, db_path)
    elif db:
        console.print(f"[cyan]Running against: {db[:30]}...[/cyan]")
        results = run_rules(rules, db)
    else:
        console.print("[red]Provide --db or --duckdb flag[/red]")
        raise click.Abort()

    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)
    pass_rate = passed / len(results) * 100 if results else 0

    if output == "table":
        t = Table(title=f"Quality Results — {pass_rate:.0f}% pass rate", box=box.ROUNDED, show_lines=True)
        t.add_column("Status", width=6)
        t.add_column("Rule", style="cyan")
        t.add_column("Table", style="white")
        t.add_column("Type", style="dim")
        t.add_column("Severity")
        t.add_column("Failures", justify="right")
        t.add_column("ms", justify="right", style="dim")

        for r in results:
            status = "[green]✅[/green]" if r.passed else "[red]❌[/red]"
            sev_color = {"ERROR": "red", "WARNING": "yellow", "INFO": "blue"}.get(r.rule.severity, "white")
            failures = str(r.failures) if not r.error else f"ERR: {r.error[:20]}"
            t.add_row(status, r.rule.name, r.rule.table, r.rule.rule_type,
                      f"[{sev_color}]{r.rule.severity}[/{sev_color}]",
                      failures, str(r.duration_ms))
        console.print(t)

    elif output == "markdown":
        report = generate_report(results)
        console.print(report)
        if save:
            with open(save, "w") as f:
                f.write(report)
            console.print(f"\n[green]Saved to {save}[/green]")

    elif output == "json":
        result_json = to_json(results)
        console.print(result_json)
        if save:
            with open(save, "w") as f:
                f.write(result_json)

    console.print(f"\n[bold]Result:[/bold] {passed}/{len(results)} passed ({pass_rate:.0f}%)")

    if fail_on_error and failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
