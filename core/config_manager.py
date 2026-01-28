"""Configuration management system for skill evaluation."""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
import json


class ConfigManager:
    """Manage skill evaluation configuration."""

    def __init__(self, config_file: str = ".skill-eval.yaml"):
        self.config_file = Path(config_file)
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return yaml.safe_load(f)
        return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            'default_format': 'table',
            'cache_enabled': True,
            'cache_ttl': 86400,
            'llm_enabled': True,
            'llm_model': 'claude-3-5-sonnet-20241022',
            'llm_temperature': 0.3,
            'llm_max_tokens': 1024,
            'presets': {
                'default': 'standard',
                'strict': 'strict',
                'lenient': 'lenient'
            },
            'dimensions': {
                'structure_integrity': {
                    'weight': 0.20,
                    'enabled': True
                },
                'content_quality': {
                    'weight': 0.25,
                    'enabled': True
                },
                'metadata_quality': {
                    'weight': 0.15,
                    'enabled': True
                },
                'resources_organization': {
                    'weight': 0.15,
                    'enabled': True
                },
                'utility': {
                    'weight': 0.15,
                    'enabled': True
                },
                'maintainability': {
                    'weight': 0.10,
                    'enabled': True
                }
            },
            'rules': {
                'disabled': [],
                'custom_weights': {}
            },
            'cli': {
                'show_progress': True,
                'color_output': True,
                'verbose': False
            },
            'cost': {
                'max_monthly_cost': 50.0,
                'warn_threshold_percent': 80.0,
                'currency': 'USD'
            }
        }

    def save(self):
        """Save configuration to file."""
        with open(self.config_file, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
        print(f"Configuration saved to {self.config_file}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any):
        """Set configuration value."""
        keys = key.split('.')
        config = self.config
        for i, k in enumerate(keys[:-1]):
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def enable_dimension(self, dimension: str):
        """Enable a dimension."""
        self.set(f'dimensions.{dimension}.enabled', True)

    def disable_dimension(self, dimension: str):
        """Disable a dimension."""
        self.set(f'dimensions.{dimension}.enabled', False)

    def set_dimension_weight(self, dimension: str, weight: float):
        """Set dimension weight."""
        self.set(f'dimensions.{dimension}.weight', weight)

    def disable_rule(self, rule_id: str):
        """Disable a rule."""
        disabled = self.get('rules.disabled', [])
        if rule_id not in disabled:
            disabled.append(rule_id)
        self.set('rules.disabled', disabled)

    def enable_rule(self, rule_id: str):
        """Enable a rule."""
        disabled = self.get('rules.disabled', [])
        if rule_id in disabled:
            disabled.remove(rule_id)
            self.set('rules.disabled', disabled)

    def set_rule_weight(self, rule_id: str, weight: float):
        """Set custom weight for a rule."""
        weights = self.get('rules.custom_weights', {})
        weights[rule_id] = weight
        self.set('rules.custom_weights', weights)

    def reset_to_default(self):
        """Reset configuration to defaults."""
        self.config = self._get_default_config()
        self.save()
        print("Configuration reset to defaults")

    def export_config(self, export_file: str):
        """Export configuration to file."""
        with open(export_file, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
        print(f"Configuration exported to {export_file}")

    def import_config(self, import_file: str):
        """Import configuration from file."""
        with open(import_file, 'r') as f:
            imported_config = yaml.safe_load(f)
        self.config.update(imported_config)
        self.save()
        print(f"Configuration imported from {import_file}")

    def validate(self) -> Dict[str, Any]:
        """Validate current configuration."""
        issues = []
        warnings = []

        total_weight = sum(
            self.get(f'dimensions.{dim}.weight', 0)
            for dim in ['structure_integrity', 'content_quality', 'metadata_quality',
                     'resources_organization', 'utility', 'maintainability']
            if self.get(f'dimensions.{dim}.enabled', True)
        )

        if abs(total_weight - 1.0) > 0.01:
            issues.append(f"Dimension weights sum to {total_weight:.2f}, should be 1.0")

        if self.get('cost.max_monthly_cost', 0) < 0:
            issues.append("Monthly cost limit must be positive")

        if not (0 <= self.get('llm_temperature', 0.3) <= 2.0):
            issues.append("LLM temperature must be between 0 and 2")

        if self.get('llm_max_tokens', 1024) < 1:
            issues.append("LLM max tokens must be at least 1")

        if self.get('cache_ttl', 86400) < 0:
            issues.append("Cache TTL must be positive")

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings
        }

    def get_cli_args(self) -> Dict[str, Any]:
        """Get CLI-ready configuration arguments."""
        return {
            'format': self.get('default_format', 'table'),
            'use_cache': self.get('cache_enabled', True),
            'use_llm': self.get('llm_enabled', True),
            'parallel': False,
            'verbose': self.get('cli.verbose', False)
        }

    def print_config(self):
        """Print current configuration."""
        print("=== Skill Evaluator Configuration ===\n")
        self._print_section("Output", {
            'Default Format': self.get('default_format'),
            'Show Progress': self.get('cli.show_progress'),
            'Color Output': self.get('cli.color_output'),
            'Verbose': self.get('cli.verbose')
        })
        self._print_section("Cache", {
            'Enabled': self.get('cache_enabled'),
            'TTL': f"{self.get('cache_ttl', 86400)}s",
            'Directory': str(Path.home() / '.skill_eval_cache')
        })
        self._print_section("LLM", {
            'Enabled': self.get('llm_enabled'),
            'Model': self.get('llm_model'),
            'Temperature': self.get('llm_temperature'),
            'Max Tokens': self.get('llm_max_tokens')
        })
        self._print_section("Cost Control", {
            'Max Monthly': f"${self.get('cost.max_monthly_cost', 50.0):.2f}",
            'Warn Threshold': f"{self.get('cost.warn_threshold_percent', 80.0)}%"
        })
        self._print_section("Dimensions", self.get('dimensions', {}))

    def _print_section(self, title: str, data: Dict[str, Any]):
        """Print configuration section."""
        print(f"\n{title}:")
        for key, value in data.items():
            print(f"  {key}: {value}")


def load_global_config() -> ConfigManager:
    """Load global configuration."""
    config_path = Path.home() / '.skill-eval' / 'config.yaml'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    return ConfigManager(str(config_path))


def load_project_config(project_dir: str) -> ConfigManager:
    """Load project-specific configuration."""
    config_path = Path(project_dir) / '.skill-eval.yaml'
    return ConfigManager(str(config_path))


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        action = sys.argv[1]
        config = load_global_config()

        if action == 'show':
            config.print_config()
        elif action == 'validate':
            validation = config.validate()
            if validation['valid']:
                print("✅ Configuration is valid")
            else:
                print("❌ Configuration issues found:")
                for issue in validation['issues']:
                    print(f"  • {issue}")
        elif action == 'reset':
            config.reset_to_default()
        else:
            print(f"Unknown action: {action}")
            print("Available actions: show, validate, reset")
    else:
        config = load_global_config()
        config.print_config()
