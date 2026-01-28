"""Base rule class for skill evaluation rules."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from pathlib import Path
import time


@dataclass
class RuleResult:
    """Rule evaluation result."""
    rule_id: str
    rule_name: str
    passed: bool
    score: int
    severity: str
    issues: List[str]
    suggestions: List[str]
    evidence: Dict[str, Any]
    execution_time: float
    rule_type: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "passed": self.passed,
            "score": self.score,
            "severity": self.severity,
            "issues": self.issues,
            "suggestions": self.suggestions,
            "evidence": self.evidence,
            "execution_time": self.execution_time,
            "rule_type": self.rule_type
        }


class BaseRule(ABC):
    """Base class for evaluation rules."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.rule_id = config.get("id")
        self.rule_name = config.get("name")
        self.severity = config.get("severity", "medium")
        self.score_impact = config.get("score_impact", 100)
        self.rule_type = config.get("type", "rule_based")
    
    @abstractmethod
    def evaluate(self, skill_path: str, context: Dict[str, Any]) -> RuleResult:
        """Execute evaluation."""
        pass
    
    def get_cache_key(self, skill_path: str, context: Dict) -> Optional[str]:
        """Generate cache key for this rule."""
        return None
