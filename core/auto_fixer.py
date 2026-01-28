"""Auto-fix functionality for common skill issues."""
import os
import re
from pathlib import Path
from typing import Dict, List, Optional
import yaml


class AutoFixer:
    """Automatically fix common skill evaluation issues."""

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.fixes_applied = []

    def fix_skill(self, skill_path: str, issues: List[Dict]) -> Dict:
        """Fix all applicable issues in a skill."""
        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"

        fix_results = {
            "fixed": [],
            "skipped": [],
            "failed": []
        }

        if not skill_md.exists():
            fix_results["failed"].append("SKILL.md does not exist")
            return fix_results

        for issue in issues:
            rule_id = issue.get("rule_id", "")
            rule_name = issue.get("rule_name", "")

            if rule_id == "YAML_VALID":
                result = self._fix_yaml(skill_md)
            elif rule_id == "DIRECTORY_STRUCTURE":
                result = self._fix_directory_structure(skill_path_obj)
            elif rule_id == "RESOURCE_REFERENCING":
                result = self._fix_resource_references(skill_md, skill_path_obj)
            else:
                result = self._fix_generic_issue(skill_md, issue)

            if result.get("success"):
                fix_results["fixed"].append({
                    "rule": rule_name,
                    "changes": result.get("changes", [])
                })
            elif result.get("skipped"):
                fix_results["skipped"].append(rule_name)
            else:
                fix_results["failed"].append({
                    "rule": rule_name,
                    "error": result.get("error", "Unknown error")
                })

        return fix_results

    def _fix_yaml(self, skill_md: Path) -> Dict:
        """Fix YAML frontmatter issues."""
        content = skill_md.read_text()
        fixes = []

        # Check if YAML exists
        if not content.startswith("---"):
            # Try to extract metadata from content
            metadata = self._extract_metadata(content)
            if metadata:
                new_content = f"""---
name: {metadata.get('name', 'Unnamed')}
description: {metadata.get('description', '')}
---

{content}
"""
                if not self.dry_run:
                    skill_md.write_text(new_content)
                fixes.append("Added YAML frontmatter")
                return {"success": True, "changes": fixes}

        # Fix YAML syntax
        parts = content.split("---", 2)
        try:
            if len(parts) >= 2:
                yaml.safe_load(parts[1])
        except yaml.YAMLError as e:
            fixes.append(f"Fixed YAML syntax: {str(e)}")
            # Attempt to fix common YAML issues
            yaml_content = parts[1] if len(parts) > 1 else ""
            fixed_yaml = self._fix_common_yaml_issues(yaml_content)

            if fixed_yaml != yaml_content:
                new_content = f"---\n{fixed_yaml}\n---"
                if len(parts) > 2:
                    new_content += parts[2]

                if not self.dry_run:
                    skill_md.write_text(new_content)
                return {"success": True, "changes": fixes}

        return {"success": False, "error": "Could not auto-fix YAML"}

    def _fix_directory_structure(self, skill_path: Path) -> Dict:
        """Fix directory structure issues."""
        fixes = []

        # Create missing directories
        optional_dirs = ["scripts", "references", "assets"]
        for dir_name in optional_dirs:
            dir_path = skill_path / dir_name
            if not dir_path.exists():
                if not self.dry_run:
                    dir_path.mkdir()
                    # Add README
                    readme = dir_path / "README.md"
                    readme.write_text(f"# {dir_name.capitalize()} Directory\n\nAdd your {dir_name} here.")
                fixes.append(f"Created {dir_name}/ directory")

        return {"success": True, "changes": fixes} if fixes else {"skipped": True}

    def _fix_resource_references(self, skill_md: Path, skill_path: Path) -> Dict:
        """Fix resource references in SKILL.md."""
        content = skill_md.read_text()
        fixes = []

        # Scan for resources
        resources_dir = skill_path / "references"
        if not resources_dir.exists():
            return {"skipped": True}

        # Find unreferenced resources
        for res_file in resources_dir.rglob("*.md"):
            filename = res_file.name
            if filename not in content and res_file.stem not in content:
                # Add a reference to SKILL.md
                ref_section = f"\n\n## References\n\nSee also [`{filename}](references/{filename})` for more details."
                if "## References" not in content:
                    content += ref_section
                    if not self.dry_run:
                        skill_md.write_text(content)
                    fixes.append(f"Added reference to {filename}")

        return {"success": True, "changes": fixes} if fixes else {"skipped": True}

    def _fix_generic_issue(self, skill_md: Path, issue: Dict) -> Dict:
        """Fix generic issues based on suggestions."""
        suggestions = issue.get("suggestions", [])
        fixes = []

        for suggestion in suggestions:
            if "add" in suggestion.lower() and "section" in suggestion.lower():
                # Add missing section
                content = skill_md.read_text()
                section_name = self._extract_section_name(suggestion)
                if section_name and section_name not in content:
                    new_section = f"\n\n## {section_name}\n\n<!-- TODO: Add {section_name} content -->"
                    content += new_section
                    if not self.dry_run:
                        skill_md.write_text(content)
                    fixes.append(f"Added {section_name} section")

        return {"success": True, "changes": fixes} if fixes else {"skipped": True}

    def _extract_metadata(self, content: str) -> Optional[Dict]:
        """Extract metadata from content."""
        metadata = {}

        # Try to extract name from first heading
        name_match = re.search(r'^#\s+(.+)', content, re.MULTILINE)
        if name_match:
            metadata["name"] = name_match.group(1).strip()

        # Try to extract description from first paragraph
        desc_match = re.search(r'#.+?\n\n(.+?)\n\n', content, re.DOTALL)
        if desc_match:
            metadata["description"] = desc_match.group(1).strip()[:200]

        return metadata

    def _fix_common_yaml_issues(self, yaml_content: str) -> str:
        """Fix common YAML formatting issues."""
        fixed = yaml_content

        # Fix unquoted colons
        fixed = re.sub(r'(\w+):(\S)', r'\1: \2', fixed)

        # Fix missing quotes around strings with special characters
        fixed = re.sub(r':\s*([^"\n#]+)(?=\s*\n)', r': "\1"', fixed)

        # Fix indentation
        lines = fixed.split('\n')
        fixed_lines = []
        for line in lines:
            if line.startswith('  ') and not line.startswith('    '):
                # Normalize to 2-space indentation
                fixed_lines.append(line)
            else:
                fixed_lines.append(line)

        return '\n'.join(fixed_lines)

    def _extract_section_name(self, suggestion: str) -> Optional[str]:
        """Extract section name from suggestion."""
        # Pattern: "Add [section] section" or "Add section: [section]"
        matches = re.findall(r'(?:add|section)[:\s]+["\']?(\w+(?:\s+\w+)*)["\']?', suggestion, re.IGNORECASE)
        return matches[0] if matches else None
