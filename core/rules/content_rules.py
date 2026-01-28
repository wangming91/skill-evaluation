"""Content quality rules."""
import time
from pathlib import Path
from core.rules.base_rule import BaseRule, RuleResult


class ContentLengthRule(BaseRule):
    """Check content length constraints."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        max_lines = self.config.get("config", {}).get("max_lines", 500)
        line_count = context.get("line_count", 0)

        try:
            line_count_int = int(line_count)
        except (ValueError, TypeError):
            line_count_int = 0

        issues = []
        suggestions = []

        if line_count_int > max_lines:
            issues.append(f"SKILL.md is too long: {line_count_int} lines (max {max_lines})")
            suggestions.append([
                f"Split content into smaller parts",
                f"Move detailed content to references/ directory",
                f"Keep SKILL.md under {max_lines} lines for clarity"
            ])
            passed = False
        else:
            passed = True

        excess_lines = max(0, line_count_int - max_lines)
        score_deduction = min(50, (excess_lines / max_lines) * 100)
        score = int(100 - score_deduction)

        evidence = {
            "line_count": line_count_int,
            "max_lines": max_lines,
            "excess_lines": excess_lines
        }

        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=passed,
            score=score,
            severity=self.severity,
            issues=issues,
            suggestions=suggestions,
            evidence=evidence,
            execution_time=time.time() - start_time,
            rule_type=self.rule_type
        )
