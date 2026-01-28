"""Skill evaluation CLI tool."""
import click
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.engine import SkillEvaluationEngine
from core.history_tracker import HistoryTracker
from core.auto_fixer import AutoFixer


@click.group()
def cli():
    """Skill Evaluator - Evaluate and improve skill quality."""
    pass


@cli.command()
@click.argument('skill_path', type=click.Path(exists=True))
@click.option('--format', type=click.Choice(['markdown', 'json', 'html', 'table']), default='markdown')
@click.option('--output', '-o', type=click.Path())
@click.option('--no-cache', is_flag=True, default=False)
@click.option('--no-llm', is_flag=True, default=False)
@click.option('--parallel', '-p', is_flag=True, default=False)
@click.option('--verbose', '-v', is_flag=True, default=False)
@click.option('--provider', type=click.Choice(['anthropic', 'zhipu', 'auto']), default='auto',
              help='LLM provider (auto-detect, anthropic, or zhipu)')
def evaluate(skill_path, format, output, no_cache, no_llm, parallel, verbose, provider):
    """Evaluate a single skill."""

    provider_name = None if provider == 'auto' else provider
    engine = SkillEvaluationEngine(use_llm=not no_llm, llm_provider=provider_name)
    
    result = engine.evaluate_skill(
        skill_path,
        use_cache=not no_cache,
        parallel=parallel
    )
    
    if format == 'json':
        import json
        output_content = json.dumps(result, indent=2)
    elif format == 'html':
        output_content = _format_html(result)
    elif format == 'table':
        output_content = _format_table(result)
    else:
        output_content = _format_markdown(result)
    
    if output:
        Path(output).write_text(output_content)
        click.echo(f"Report saved to {output}")
    else:
        click.echo(output_content)
    
    _show_next_steps(result)


@cli.command()
@click.argument('skills_dir', type=click.Path(exists=True))
@click.option('--format', type=click.Choice(['markdown', 'json']), default='markdown')
@click.option('--output', '-o', type=click.Path())
@click.option('--no-llm', is_flag=True, default=False)
@click.option('--provider', type=click.Choice(['anthropic', 'zhipu', 'auto']), default='auto',
              help='LLM provider (auto-detect, anthropic, or zhipu)')
def batch(skills_dir, format, output, no_llm, provider):
    """Evaluate all skills in directory."""

    from rich.progress import track

    provider_name = None if provider == 'auto' else provider
    engine = SkillEvaluationEngine(use_llm=not no_llm, llm_provider=provider_name)
    skills_dir = Path(skills_dir)
    skills = [d for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").exists()]
    
    results = []
    
    for skill_path in track(skills, description="Evaluating skills..."):
        result = engine.evaluate_skill(str(skill_path), use_cache=not no_llm)
        results.append(result)
        
        history = HistoryTracker()
        history.save_evaluation(str(skill_path), result)
    
    summary = _generate_batch_summary(results)
    
    if output:
        Path(output).write_text(summary)
        click.echo(f"Summary saved to {output}")
    else:
        click.echo(summary)


@cli.command()
@click.argument('skill1_path', type=click.Path(exists=True))
@click.argument('skill2_path', type=click.Path(exists=True))
@click.option('--format', type=click.Choice(['markdown', 'table']), default='table')
@click.option('--no-llm', is_flag=True, default=False)
@click.option('--provider', type=click.Choice(['anthropic', 'zhipu', 'auto']), default='auto',
              help='LLM provider (auto-detect, anthropic, or zhipu)')
def compare(skill1_path, skill2_path, format, no_llm, provider):
    """Compare two skills side by side."""

    provider_name = None if provider == 'auto' else provider
    engine = SkillEvaluationEngine(use_llm=not no_llm, llm_provider=provider_name)
    
    result1 = engine.evaluate_skill(skill1_path, use_cache=False)
    result2 = engine.evaluate_skill(skill2_path, use_cache=False)
    
    if format == 'table':
        _print_comparison_table(result1, result2)
    else:
        comparison = _generate_comparison_markdown(result1, result2)
        click.echo(comparison)


@cli.command()
@click.argument('skill_path', type=click.Path(exists=True))
@click.option('--dry-run', is_flag=True, default=False)
@click.option('--interactive', '-i', is_flag=True, default=False)
def fix(skill_path, dry_run, interactive):
    """Auto-fix common issues in a skill."""
    
    from rich.console import Console
    console = Console()
    
    engine = SkillEvaluationEngine(use_llm=False)
    
    result = engine.evaluate_skill(skill_path, use_cache=False)
    
    failed_rules = [r for r in result.get("all_results", []) if not r.get("passed", False)]
    
    if not failed_rules:
        console.print("[green]✅ No issues found! Skill is already in good shape.", style="bold")
        return
    
    console.print(f"[yellow]Found [magenta]{len(failed_rules)}[/magenta] issues. Starting auto-fix...[/yellow]")
    
    fixer = AutoFixer(dry_run=dry_run)
    fix_results = fixer.fix_skill(skill_path, failed_rules)
    
    console.print("\n[yellow]Fix Results:[/yellow]")
    console.print(f"  [green]Fixed: {len(fix_results.get('fixed', []))}[/green]")
    
    for fix in fix_results.get('fixed', []):
        console.print(f"  [green]✓[/green] {fix['rule']}: {', '.join(fix.get('changes', []))}")
    
    skipped = len(fix_results.get('skipped', []))
    if skipped > 0:
        console.print(f"  [yellow]⏭️  Skipped: {skipped}[/yellow]")
    
    errors = len(fix_results.get('failed', []))
    if errors > 0:
        console.print(f"  [red]❌ Failed: {errors}[/red]")
        for err in fix_results.get('failed', []):
            console.print(f"  [red]  • {err['rule']}: {err.get('error', 'Unknown')}[/red]")
    
    if dry_run:
        console.print("\n[yellow]💡 Dry-run mode: No changes were made. Use without --dry-run to apply fixes.[/yellow]")
    else:
        console.print("\n✅ All fixes applied successfully")
    
    if interactive:
        click.confirm("\nDo you want to run a full evaluation now?", default=True, abort=True)


@cli.command()
@click.argument('skill_path', type=click.Path(exists=True))
@click.option('--show-trend', is_flag=True, default=False)
def history(skill_path, show_trend):
    """Show evaluation history for a skill."""
    
    from rich.console import Console
    console = Console()
    
    tracker = HistoryTracker()
    skill_name = Path(skill_path).name
    
    history = tracker.get_history(skill_name)
    
    if not history:
        console.print(f"[yellow]⚠️  No history found for {skill_name}[/yellow]")
        return
    
    console.print(f"[green]Found {len(history)} evaluations for {skill_name}:[/green]\n")
    
    for i, eval_result in enumerate(history[-10:], 1):
        timestamp = eval_result.get("timestamp", 0)
        from datetime import datetime
        date_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")
        score = eval_result.get("total_score", 0)
        grade = eval_result.get("grade", "N/A")
        
        console.print(f"  [cyan]{i+1}.[/cyan] {date_str} - [bold cyan]{score}/100[/bold] ({grade})")
    
    if show_trend:
        trend = tracker.get_trend(skill_name)
        
        console.print("\n[yellow]📈 Trend Analysis:[/yellow]")
        console.print(f"  Status: {trend['trend'].capitalize()}")
        console.print(f"  First Score: {trend['first_score']}")
        console.print(f"  Last Score: {trend['last_score']}")
        console.print(f"  Improvement: {trend['improvement']:+.1f}")
        
        if trend.get('change_percent'):
            console.print(f"  Change: {trend['change_percent']:+.1f}%")
    
    console.print()


def _format_markdown(result: dict) -> str:
    """Format result as markdown."""
    md = f"""# Skill Evaluation Report

## Overview
- **Skill Name**: {result['skill_name']}
- **Skill Path**: {result['skill_path']}
- **Overall Score**: {result['total_score']}/100
- **Grade**: {result['grade']}

## Dimension Scores

| Dimension | Score | Weight | Weighted Score |
|-----------|-------|--------|---------------|
"""
    
    for dim_name, dim_data in result['dimension_scores'].items():
        md += f"| {dim_name.replace('_', ' ').title()} | {dim_data['score']}/100 | {dim_data['weight']*100:.0f}% | {dim_data['weighted_score']:.1f} |\n"
    
    md += f"| **Overall**: {result['total_score']}/100 ({result['grade']})\n\n"
    
    md += "## Key Findings\n\n"
    
    passed = [r for r in result.get("all_results", []) if r.get("passed")]
    failed = [r for r in result.get("all_results", []) if not r.get("passed")]
    
    md += "### Strengths ✅\n\n"
    for rule in passed:
        md += f"- ✅ {rule['rule_name']}\n"
    
    md += "\n### Issues ❌\n\n"
    for rule in failed:
        md += f"- ❌ {rule['rule_name']} (Severity: {rule.get('severity', 'unknown')})\n"
        if rule.get('issues'):
            md += f"  - Issues: {', '.join(rule.get('issues', []))}\n"
    
    md += "\n## Detailed Analysis\n\n"
    for dim_name, dim_data in result['dimension_scores'].items():
        md += f"### {dim_name.replace('_', ' ').title()}\n\n"
        md += f"Score: {dim_data['score']}/100\n\n"
        
        for rule in dim_data['results']:
            status = "✅" if rule['passed'] else "❌"
            md += f"- {status} **{rule['rule_name']}**: {rule['score']}/100\n"
            
            if not rule['passed'] and rule.get('issues'):
                md += f"  - Issues: {', '.join(rule.get('issues', []))}\n"
            
            if rule.get('suggestions'):
                md += f"  - Suggestions: {', '.join(rule.get('suggestions', []))}\n"
        
        md += "\n"
    
    return md


def _format_table(result: dict) -> str:
    """Format result as table."""
    from rich.console import Console
    from rich.table import Table
    
    console = Console()
    table = Table(title=f"Skill Evaluation: {result['skill_name']}")
    
    table.add_column("Dimension", style="cyan")
    table.add_column("Score", style="magenta")
    table.add_column("Weight", style="yellow")
    table.add_column("Status", style="green")
    
    for dim_name, dim_data in result['dimension_scores'].items():
        status = "✅" if dim_data['score'] >= 70 else "❌"
        table.add_row(
            dim_name.replace('_', ' ').title(),
            f"{dim_data['score']}/100",
            f"{dim_data['weight']*100:.0f}%",
            status
        )
    
    table.add_row(
        "[bold]Total[/bold]",
        f"[bold]{result['total_score']}/100[/bold]",
        "100%",
        f"[bold]{result['grade']}[/bold]"
    )
    
    console.print(table)
    return ""


def _format_html(result: dict) -> str:
    """Format result as HTML."""
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Skill Evaluation Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
            line-height: 1.6;
            color: #1a1a1a1;
            background-color: #fafafa;
        }}
        .scorecard {{
            max-width: 800px;
            margin: 0 auto;
            padding: 2rem;
        }}
        .score {{
            text-align: center;
            font-size: 3rem;
            color: #333;
            font-weight: bold;
        }}
        .grade {{
            text-align: center;
            font-size: 2.5rem;
            font-weight: bold;
            margin-top: 0.5rem;
        }}
        .score-large {{
            font-size: 4rem;
            color: #333;
            text-align: center;
        }}
        .dimension-score {{
            margin: 1rem 0;
        padding: 1rem;
            border-left: 3px solid #ddd;
        }}
        .dimension-header {{
            font-size: 0.9rem;
            color: #666;
            margin-bottom: 0.5rem;
            font-weight: bold;
        }}
        .pass {{
            color: #52c41;
            font-weight: bold;
        }}
        .fail {{
            color: #ff6b6;
        font-weight: bold;
        }}
        .rule-item {{
            margin: 0.5rem 0;
            font-size: 0.9rem;
        }}
        .suggestions {{
            margin-top: 0.25rem;
            color: #666;
            font-size: 0.85rem;
        }}
    </style>
</head>
<body>
    <div class="scorecard">
        <h1>Skill Evaluation Report</h1>
        <div class="score">
            <div class="score-large">{result['total_score']}</div>
            <div class="grade">{result['grade']}</div>
        </div>
        <div class="scorecard">
"""
    
    for dim_name, dim_data in result['dimension_scores'].items():
        score = dim_data['score']
        status_class = "pass" if score >= 70 else "fail"
        
        html += f"""    <div class="dimension-score">
                <div class="dimension-header">{dim_name.replace('_', ' ').title()}</div>
                <div class="score">{score}/100</div>
                <div class="status {status_class}">{"PASS" if score >= 70 else "FAIL"}</div>
                
                <div class="rules">"""
        
        for rule in dim_data['results']:
            rule_passed = rule['passed']
            status = "pass" if rule_passed else "fail"
            html += f"""                    <div class="rule-item {status}">
                        <div class="rule-name">{rule['rule_name']}</div>
                        <div class="score">{rule['score']}/100</div>
                        """
            
            if not rule_passed and rule['issues']:
                html += f"""                        <div class="issues">
                            {', '.join([f'<div class="issue">• {issue}</div>' for issue in rule['issues']])}
                        </div>"""
            
            if rule['suggestions']:
                html += f"""                        <div class="suggestions">
                            {', '.join([f'<div class="suggestion">• {sugg}</div>' for sugg in rule['suggestions']])}
                        </div>"""
            
            html += """                    </div>"""
        
        html += """                </div>
            </div>
    </div>
</body>
</html>
"""

    return html


def _generate_batch_summary(results: list) -> str:
    """Generate batch evaluation summary."""
    summary = "# Batch Evaluation Summary\n\n"
    
    summary += "## Overview\n\n"
    summary += f"- Total Skills Evaluated: {len(results)}\n"
    
    if results:
        avg_score = sum(r['total_score'] for r in results) / len(results)
        summary += f"- Average Score: {avg_score:.1f}/100\n"
        
        passed = sum(1 for r in results if r['total_score'] >= 70)
        summary += f"- Skills Passing Quality Gate: {passed}/{len(results)}\n"
    
    summary += "\n## Results\n\n"
    summary += "| Skill Name | Score | Grade |\n"
    summary += "|------------|-------|------|\n"
    
    for result in results:
        status_color = "green" if result['total_score'] >= 70 else "red"
        summary += f"| {result['skill_name']} | {result['total_score']}/100 | {result['grade']} |\n"
    
    return summary


def _print_comparison_table(result1, result2):
    """Print comparison as formatted table."""
    from rich.console import Console
    from rich.table import Table
    
    console = Console()
    table = Table(title="Skill Comparison")
    
    table.add_column("Dimension", style="cyan")
    table.add_column("Skill 1", style="magenta")
    table.add_column("Skill 2", style="green")
    table.add_column("Change", style="yellow")
    
    dims1 = result1.get('dimension_scores', {})
    dims2 = result2.get('dimension_scores', {})
    
    for dim in set(list(dims1.keys()) + list(dims2.keys())):
        score1 = dims1.get(dim, {}).get('score', 0)
        score2 = dims2.get(dim, {}).get('score', 0)
        change = score2 - score1
        
        change_str = f"{change:+.1f}"
        if change > 0:
            change_str = f"[green]{change_str}[/green]"
        elif change < 0:
            change_str = f"[red]{change_str}[/red]"
        
        table.add_row(
            dim.replace('_', ' ').title(),
            f"{score1:.1f}/100",
            f"{score2:.1f}/100",
            change_str
        )
    
    table.add_row(
        "[bold]Total[/bold]",
        f"{result1.get('total_score', 0)}/100",
        f"{result2.get('total_score', 0)}/100",
        f"{result2.get('total_score', 0) - result1.get('total_score', 0):+.1f}"
    )
    
    console.print(table)
    return ""


def _generate_comparison_markdown(result1, result2) -> str:
    """Generate comparison as markdown."""
    md = f"""# Skill Comparison Report

## Overview
- **Skill 1**: {result1.get('skill_name', 'Unknown')} ({result1.get('skill_path', '')})
- **Skill 2**: {result2.get('skill_name', 'Unknown')} ({result2.get('skill_path', '')})
- **Total Score Change**: {result2.get('total_score', 0) - result1.get('total_score', 0):+.1f}

## Dimension Comparison

| Dimension | {result1.get('skill_name', 'Unknown')} | {result2.get('skill_name', 'Unknown')} | Change |
|-----------|---------------------------|----------------------------------------|
"""
    
    dims1 = result1.get('dimension_scores', {})
    dims2 = result2.get('dimension_scores', {})
    
    for dim in set(list(dims1.keys()) + list(dims2.keys())):
        score1 = dims1.get(dim, {}).get('score', 0)
        score2 = dims2.get(dim, {}).get('score', 0)
        change = score2 - score1
        
        change_str = f"{change:+.1f}"
        if change > 0:
            change_str = f"[green]{change_str}[/green]"
        elif change < 0:
            change_str = f"[red]{change_str}[/red]"
        
        md += f"| {dim.replace('_', ' ').title()} | {score1}/100 | {score2}/100 | {change_str} |\n"
    
    return md


def _show_next_steps(result: dict):
    """Show recommended next steps."""
    score = result['total_score']
    grade = result['grade']
    
    click.echo("\n💡 Next Steps:")
    
    if grade in ["A+", "A", "A-"]:
        click.echo("✅ Excellent skill quality!")
        click.echo("  • skill-eval compare --baseline - Compare with baseline")
        click.echo("  • skill-eval report --detailed - View detailed analysis")
    elif grade in ["B+", "B", "B-"]:
        click.echo("⚠️  Good quality, room for improvement")
        failed_rules = sum(1 for r in result.get("all_results", []) if not r.get("passed"))
        if failed_rules > 0:
            click.echo(f"  • skill-eval fix {result['skill_path']} - Auto-fix {failed_rules} issues")
        click.echo("  • skill-eval report --detailed - View detailed analysis")
    else:
        click.echo("❌ Skill needs improvement")
        click.echo("  • skill-eval fix --interactive - Interactive fix")
        click.echo("  • skill-eval init --preset lenient - Use lenient mode")


if __name__ == '__main__':
    cli()
