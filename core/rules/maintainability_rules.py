"""Maintainability rules."""
from pathlib import Path
import time
from core.rules.base_rule import BaseRule, RuleResult


class RealWorldUsageRule(BaseRule):
    """Check for real-world usage examples."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)

        issues = []
        suggestions = []
        passed = True

        # Check for examples directory or examples in SKILL.md
        examples_dir = skill_path_obj / "examples"
        has_examples_dir = examples_dir.exists() and any(examples_dir.iterdir())

        # Check SKILL.md for example sections
        skill_md = skill_path_obj / "SKILL.md"
        has_examples_in_md = False
        if skill_md.exists():
            content = skill_md.read_text()
            has_examples_in_md = "example" in content.lower() or "Example" in content

        if not has_examples_dir and not has_examples_in_md:
            issues.append("No examples found")
            suggestions.append("Add examples/ directory or example sections in SKILL.md")
            passed = False

        score = 100 if passed else 60
        evidence = {
            "has_examples_dir": has_examples_dir,
            "has_examples_in_md": has_examples_in_md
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


class DependencyClarityRule(BaseRule):
    """Check for clear dependency documentation."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"

        issues = []
        suggestions = []
        passed = True

        if not skill_md.exists():
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=False,
                score=0,
                severity=self.severity,
                issues=["SKILL.md not found"],
                suggestions=["Create SKILL.md first"],
                evidence={},
                execution_time=time.time() - start_time,
                rule_type=self.rule_type
            )

        content = skill_md.read_text()

        # Check for dependency sections
        has_dependency_section = "depend" in content.lower()
        has_requirement_section = "require" in content.lower()
        has_install_section = "install" in content.lower()

        if not any([has_dependency_section, has_requirement_section, has_install_section]):
            issues.append("Dependencies not documented")
            suggestions.append("Document dependencies, requirements, or installation instructions")
            passed = False

        score = 100 if passed else 60
        evidence = {
            "has_dependency_section": has_dependency_section,
            "has_requirement_section": has_requirement_section,
            "has_install_section": has_install_section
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


class ErrorHandlingRule(BaseRule):
    """Check for error handling documentation."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"

        issues = []
        suggestions = []
        passed = True

        if not skill_md.exists():
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=False,
                score=0,
                severity=self.severity,
                issues=["SKILL.md not found"],
                suggestions=["Create SKILL.md first"],
                evidence={},
                execution_time=time.time() - start_time,
                rule_type=self.rule_type
            )

        content = skill_md.read_text().lower()

        # Check for error handling mentions
        has_error_handling = "error" in content or "exception" in content
        has_troubleshooting = "troubleshoot" in content or "troubleshoot" in content
        has_fail_handling = "fail" in content or "failure" in content

        if not any([has_error_handling, has_troubleshooting, has_fail_handling]):
            issues.append("Error handling not documented")
            suggestions.append("Add error handling or troubleshooting documentation")
            passed = False

        score = 100 if passed else 60
        evidence = {
            "has_error_handling": has_error_handling,
            "has_troubleshooting": has_troubleshooting,
            "has_fail_handling": has_fail_handling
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
