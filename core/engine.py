"""Core skill evaluation engine."""
import os
import yaml
import hashlib
import json
from pathlib import Path
from typing import Dict, List
from .cache.cache_manager import CacheManager
from .llm.llm_service import LLMService
from .rules.registry import RuleRegistry


class SkillEvaluationEngine:
    """Main skill evaluation engine."""
    
    def __init__(self, config_dir: str = "config", use_llm: bool = True,
                 llm_provider: str = None, **llm_config):
        self.config_dir = Path(config_dir)
        self.use_llm = use_llm

        self.cache = CacheManager()
        if use_llm:
            from .llm.llm_service import LLMService
            self.llm_service = LLMService(
                cache_manager=self.cache,
                provider=llm_provider,
                **llm_config
            )
        else:
            self.llm_service = None
        self.rule_registry = RuleRegistry()
        self.rule_registry = RuleRegistry()
        
        from .rules import register_default_rules
        register_default_rules(self.rule_registry, self.llm_service)
        
        self.rules_config = self._load_config("rules.yaml")
        self.weights_config = self._load_config("presets/standard.yaml")
        self.prompts_config = self._load_config("prompts.yaml")
    
    def evaluate_skill(
        self,
        skill_path: str,
        use_cache: bool = True,
        parallel: bool = False
    ) -> Dict:
        """Evaluate a single skill."""
        context = self._prepare_context(skill_path)
        
        dimension_scores = {}
        all_results = []
        
        for dimension, config in self.rules_config["dimensions"].items():
            rule_results = self._execute_rules(
                config["rules"],
                skill_path,
                context,
                use_cache,
                parallel=parallel
            )

            dimension_score = self._calculate_dimension_score(
                rule_results,
                config["weight"],
                config
            )

            results_as_dicts = [
                r.to_dict() if hasattr(r, 'to_dict') else r
                for r in rule_results
            ]

            dimension_scores[dimension] = {
                "score": dimension_score,
                "weight": config["weight"],
                "weighted_score": dimension_score * config["weight"],
                "results": results_as_dicts
            }

            all_results.extend(results_as_dicts)
        
        total_score = sum(
            dim["weighted_score"]
            for dim in dimension_scores.values()
        )
        
        evaluation_result = {
            "skill_path": skill_path,
            "skill_name": context.get("name", "unknown"),
            "total_score": total_score,
            "grade": self._calculate_grade(total_score),
            "dimension_scores": dimension_scores,
            "all_results": all_results,
            "timestamp": self._get_timestamp()
        }
        
        cache_key = self._generate_eval_cache_key(skill_path, context)
        self.cache.set(cache_key, evaluation_result)
        
        return evaluation_result
    
    def _prepare_context(self, skill_path: str) -> Dict:
        """Prepare evaluation context."""
        skill_path_obj = Path(skill_path)
        skill_md = skill_path_obj / "SKILL.md"
        
        context = {"skill_path": skill_path}
        
        if skill_md.exists():
            content = skill_md.read_text()
            
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 2:
                    try:
                        metadata = yaml.safe_load(parts[1])
                        context.update(metadata)
                        if len(parts) >= 3:
                            context["body"] = parts[2].strip()
                        else:
                            context["body"] = ""
                    except yaml.YAMLError:
                        pass
            
            context["full_content"] = content
            context["line_count"] = str(len(content.splitlines()))
        
        context["resources"] = self._scan_resources(skill_path_obj)
        
        return context
    
    def _scan_resources(self, skill_path: Path) -> Dict:
        """Scan skill resources."""
        result = {}
        
        for resource_type in ["scripts", "references", "assets"]:
            resource_dir = skill_path / resource_type
            files_list = []
            
            if resource_dir.exists():
                for file in resource_dir.rglob("*"):
                    if file.is_file():
                        files_list.append(str(file.relative_to(skill_path)))
            
            result[resource_type] = files_list
        
        return result
    
    def _execute_rules(
        self,
        rules: List[Dict],
        skill_path: str,
        context: Dict,
        use_cache: bool,
        parallel: bool = False
    ) -> List:
        """Execute evaluation rules."""
        results = []

        # Filter out LLM rules if not enabled
        applicable_rules = [
            rule_config for rule_config in rules
            if not (rule_config.get("type") == "llm_assisted" and not self.use_llm)
        ]

        # Use parallel execution if requested and enough rules
        if parallel and len(applicable_rules) > 3:
            import concurrent.futures
            import time

            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                future_to_config = {
                    executor.submit(self._execute_single_rule, rule_config, skill_path, context, use_cache): rule_config
                    for rule_config in applicable_rules
                }

                for future in concurrent.futures.as_completed(future_to_config.keys(), timeout=60):
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        rule_config = future_to_config[future]
                        error_result = {
                            "rule_id": rule_config.get("id", "unknown"),
                            "rule_name": rule_config.get("name", "unknown"),
                            "error": str(e),
                            "error_type": type(e).__name__,
                            "passed": False,
                            "score": 0,
                            "severity": "critical",
                            "issues": [f"Rule execution failed: {e}"],
                            "suggestions": ["Check rule implementation"],
                            "evidence": {},
                            "execution_time": 0,
                            "rule_type": rule_config.get("type", "unknown")
                        }
                        results.append(error_result)
                        print(f"Error executing rule {rule_config.get('id')}: {e}")
        else:
            for rule_config in applicable_rules:
                try:
                    result = self._execute_single_rule(rule_config, skill_path, context, use_cache)
                    results.append(result)
                except Exception as e:
                    error_result = {
                        "rule_id": rule_config.get("id", "unknown"),
                        "rule_name": rule_config.get("name", "unknown"),
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "passed": False,
                        "score": 0,
                        "severity": "critical",
                        "issues": [f"Rule execution failed: {e}"],
                        "suggestions": ["Check rule implementation"],
                        "evidence": {},
                        "execution_time": 0,
                        "rule_type": rule_config.get("type", "unknown")
                    }
                    results.append(error_result)
                    print(f"Error executing rule {rule_config.get('id')}: {e}")

        return results
    
    def _execute_single_rule(
        self,
        rule_config: Dict,
        skill_path: str,
        context: Dict,
        use_cache: bool
    ):
        """Execute a single evaluation rule."""
        rule = self.rule_registry.get_rule(rule_config)
        
        cache_key = rule.get_cache_key(skill_path, context)
        
        if use_cache and cache_key:
            cached = self.cache.get(cache_key)
            if cached:
                return cached
        
        import time
        start_time = time.time()
        result = rule.evaluate(skill_path, context)
        result.execution_time = time.time() - start_time

        result_dict = result.to_dict() if hasattr(result, 'to_dict') else result

        if use_cache and cache_key:
            self.cache.set(cache_key, result_dict)

        return result_dict
    
    def _calculate_dimension_score(self, rule_results, weight, dimension_config):
        """Calculate dimension score from rule results with score_impact weighting."""
        if not rule_results:
            return 0

        total_impact = sum(
            r.get("config", {}).get("score_impact", 100)
            for r in rule_results
        )

        if total_impact == 0:
            total_impact = len(rule_results) * 100

        weighted_score = sum(
            r.get("score", 0) * r.get("config", {}).get("score_impact", 100)
            for r in rule_results
        ) / total_impact

        passed_count = sum(1 for r in rule_results if r.get("passed", False))
        pass_rate_bonus = 1.2 if passed_count == len(rule_results) else 1.0

        final_score = weighted_score * pass_rate_bonus

        return int(min(100, final_score))
    
    def _calculate_grade(self, score: int) -> str:
        """Calculate grade from score."""
        if score >= 90:
            return "A+"
        elif score >= 85:
            return "A"
        elif score >= 80:
            return "A-"
        elif score >= 75:
            return "B+"
        elif score >= 70:
            return "B"
        elif score >= 65:
            return "B-"
        elif score >= 60:
            return "C+"
        elif score >= 55:
            return "C"
        elif score >= 50:
            return "D"
        else:
            return "F"
    
    def _generate_eval_cache_key(self, skill_path: str, context: Dict) -> str:
        """Generate evaluation cache key."""
        cache_str = f"{skill_path}:{hashlib.md5(json.dumps(context, sort_keys=True).encode()).hexdigest()}"
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def _get_timestamp(self) -> int:
        """Get current timestamp."""
        import time
        return int(time.time())
    
    def _load_config(self, filename: str) -> Dict:
        """Load configuration file."""
        config_path = self.config_dir / filename
        
        if not config_path.exists():
            return {}
        
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
