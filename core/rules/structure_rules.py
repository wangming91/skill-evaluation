"""Structure integrity rules."""
from pathlib import Path
import yaml
import time
from core.rules.base_rule import BaseRule, RuleResult


class SkillMdExistsRule(BaseRule):
    """Check if SKILL.md exists."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"

        passed = skill_md.exists()

        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=passed,
            score=100 if passed else 0,
            severity=self.severity,
            issues=["SKILL.md not found"] if not passed else [],
            suggestions=["Create SKILL.md file with proper structure"] if not passed else [],
            evidence={"file_exists": passed},
            execution_time=time.time() - start_time,
            rule_type=self.rule_type
        )


class YamlValidRule(BaseRule):
    """Check YAML frontmatter validity."""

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

        if not content.startswith("---"):
            issues.append("Missing YAML frontmatter")
            suggestions.append("Add YAML frontmatter with --- delimiters")
            passed = False

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 2:
                try:
                    metadata = yaml.safe_load(parts[1])
                    required_fields = self.config.get("config", {}).get("required_fields", [])

                    for field in required_fields:
                        if field not in metadata:
                            issues.append(f"Missing required field: {field}")
                            suggestions.append(f"Add '{field}' to YAML frontmatter")
                            passed = False
                except yaml.YAMLError as e:
                    issues.append(f"Invalid YAML: {str(e)}")
                    suggestions.append("Fix YAML syntax errors")
                    passed = False

        score = 100 if passed else 0

        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=passed,
            score=score,
            severity=self.severity,
            issues=issues,
            suggestions=suggestions,
            evidence={"frontmatter_valid": passed},
            execution_time=time.time() - start_time,
            rule_type=self.rule_type
        )


class DirectoryStructureRule(BaseRule):
    """Check directory structure compliance."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)
        optional_dirs = self.config.get("config", {}).get("optional_dirs", [])

        issues = []
        suggestions = []

        has_scripts = (skill_path_obj / "scripts").exists()
        has_references = (skill_path_obj / "references").exists()
        has_assets = (skill_path_obj / "assets").exists()

        score = 100

        if not any([has_scripts, has_references, has_assets]):
            issues.append("No resource directories found")
            suggestions.append("Consider creating scripts/, references/, or assets/ directories")
            score = 70

        if has_scripts and not any((skill_path_obj / "scripts").iterdir()):
            issues.append("scripts/ directory is empty")
            suggestions.append("Add scripts if needed or remove empty directory")
            score = max(score, 80)

        evidence = {
            "has_scripts": has_scripts,
            "has_references": has_references,
            "has_assets": has_assets
        }

        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=score >= 80,
            score=score,
            severity=self.severity,
            issues=issues,
            suggestions=suggestions,
            evidence=evidence,
            execution_time=time.time() - start_time,
            rule_type=self.rule_type
        )
