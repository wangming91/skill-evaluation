"""LLM-assisted rules."""
import time
from pathlib import Path
from core.rules.base_rule import BaseRule, RuleResult


class LLMAssistedRule(BaseRule):
    """Base class for LLM-assisted rules."""
    
    def __init__(self, config: dict, llm_service):
        super().__init__(config)
        self.llm_service = llm_service
        self.prompt_template_name = config.get("prompt_template", "")
    
    def get_cache_key(self, skill_path: str, context: dict) -> str:
        """Generate cache key for LLM evaluation."""
        import hashlib
        import json
        
        stable_parts = {
            "name": context.get("name", ""),
            "description": context.get("description", ""),
            "rule_id": self.rule_id
        }
        
        cache_str = f"{self.rule_id}:{json.dumps(stable_parts, sort_keys=True)}"
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        """Evaluate using LLM."""
        if not self.llm_service:
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=False,
                score=0,
                severity=self.severity,
                issues=["LLM service not available"],
                suggestions=["Enable LLM or use --no-llm flag"],
                evidence={},
                execution_time=0,
                rule_type=self.rule_type
            )
        
        prompt = self._build_prompt(context)
        
        try:
            llm_result = self.llm_service.evaluate(
                prompt=prompt,
                skill_context=context,
                use_cache=True
            )
            
            score = llm_result.get("score", 50)
            reasons = llm_result.get("reasons", [])
            suggestions = llm_result.get("suggestions", [])
            
            passed = score >= 70
            
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=passed,
                score=score,
                severity=self.severity,
                issues=[] if passed else reasons,
                suggestions=suggestions,
                evidence={
                    "llm_reasoning": reasons,
                    "llm_score": score
                },
                execution_time=0,
                rule_type=self.rule_type
            )
        
        except Exception as e:
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=False,
                score=0,
                severity=self.severity,
                issues=[f"LLM evaluation failed: {str(e)}"],
                suggestions=["Check LLM service configuration and API key"],
                evidence={"error": str(e)},
                execution_time=0,
                rule_type=self.rule_type
            )
    
    def _build_prompt(self, context: dict) -> str:
        """Build evaluation prompt from template."""
        import yaml
        
        prompts_config_path = Path(__file__).parent.parent.parent.parent / "config" / "prompts.yaml"
        
        try:
            with open(prompts_config_path, 'r') as f:
                prompts_config = yaml.safe_load(f)
        except Exception as e:
            return f"Evaluate the skill: {context.get('name', 'unknown')}"
        
        template = prompts_config.get("templates", {}).get(self.prompt_template_name, "")
        
        if not template:
            return f"Evaluate: {self.rule_name}"
        
        return self._format_template(template, context)
    
    def _format_template(self, template: str, context: dict) -> str:
        """Format template with context."""
        import re
        
        placeholders = re.findall(r'\{(\w+)\}', template)
        
        result = template
        for placeholder in placeholders:
            key = placeholder
            value = context.get(key, "")
            result = result.replace(f"{{{key}}}", str(value))
        
        return result
