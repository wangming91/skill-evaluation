"""Rule registry for managing evaluation rules."""
from typing import Dict, List, Type
from .base_rule import BaseRule


class RuleRegistry:
    """Registry for evaluation rules."""
    
    def __init__(self):
        self._rules: Dict[str, Type[BaseRule]] = {}
    
    def register(self, rule_id: str, rule_class: Type[BaseRule]):
        """Register a rule class."""
        self._rules[rule_id] = rule_class
    
    def get_rule(self, config: Dict) -> BaseRule:
        """Get a rule instance from configuration."""
        rule_id = config.get("id", "")
        rule_class = self._rules.get(rule_id)
        
        if rule_class is None:
            raise ValueError(f"Unknown rule: {rule_id}")
        
        return rule_class(config)
    
    def list_rules(self) -> List[str]:
        """List all registered rule IDs."""
        return list(self._rules.keys())
