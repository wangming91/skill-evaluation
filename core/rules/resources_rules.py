"""Resources organization rules."""
from pathlib import Path
import time
from core.rules.base_rule import BaseRule, RuleResult


class DuplicateContentRule(BaseRule):
    """Check for duplicate content between SKILL.md and references."""

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"
        references_dir = skill_path_obj / "references"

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

        skill_content = skill_md.read_text()

        # Check if references directory exists and has content
        if references_dir.exists():
            for ref_file in references_dir.rglob("*.md"):
                ref_content = ref_file.read_text()
                # Simple check for significant content overlap
                if len(ref_content) > 500 and self._has_significant_overlap(skill_content, ref_content):
                    issues.append(f"Possible duplicate content with {ref_file.name}")
                    suggestions.append(f"Move unique content from {ref_file.name} to SKILL.md or clearly distinguish it")
                    passed = False

        score = 100 if passed else 70
        evidence = {
            "has_references": references_dir.exists(),
            "checked_duplicates": len(issues) == 0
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

    def _has_significant_overlap(self, text1: str, text2: str) -> bool:
        """Check for significant content overlap."""
        import re

        # Split into paragraphs
        paras1 = [p.strip() for p in text1.split('\n\n') if p.strip() and len(p) > 100]
        paras2 = [p.strip() for p in text2.split('\n\n') if p.strip() and len(p) > 100]

        # Check if any paragraph is identical
        for p1 in paras1:
            for p2 in paras2:
                if p1 == p2:
                    return True

        return False


class ResourceReferencingRule(BaseRule):
    """Check if resources are properly referenced in SKILL.md."""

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

        skill_content = skill_md.read_text()
        resources = context.get("resources", {})

        # Check if resources exist but are not referenced
        all_resource_files = []
        for res_type, files in resources.items():
            all_resource_files.extend(files)

        unreferenced = []
        for res_file in all_resource_files:
            # Extract filename
            filename = Path(res_file).name
            if filename not in skill_content and Path(res_file).stem not in skill_content:
                unreferenced.append(res_file)

        if unreferenced:
            issues.append(f"Resources not referenced: {', '.join(unreferenced[:3])}")
            suggestions.append("Add references to resources in SKILL.md using relative paths")
            passed = False

        score = 100 if passed else 70
        evidence = {
            "total_resources": len(all_resource_files),
            "unreferenced_count": len(unreferenced)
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
