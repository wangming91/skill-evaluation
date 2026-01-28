"""Rules module initialization and registration."""
from core.rules.base_rule import BaseRule, RuleResult
from core.rules.structure_rules import SkillMdExistsRule, YamlValidRule, DirectoryStructureRule
from core.rules.content_rules import ContentLengthRule
from core.rules.llm_rules import LLMAssistedRule
from core.rules.resources_rules import DuplicateContentRule, ResourceReferencingRule
from core.rules.maintainability_rules import RealWorldUsageRule, DependencyClarityRule, ErrorHandlingRule
from core.rules.registry import RuleRegistry


def register_default_rules(registry: RuleRegistry, llm_service=None):
    """Register all default rules."""

    registry.register("SKILL_MD_EXISTS", SkillMdExistsRule)
    registry.register("YAML_VALID", YamlValidRule)
    registry.register("DIRECTORY_STRUCTURE", DirectoryStructureRule)
    registry.register("CONTENT_LENGTH", ContentLengthRule)
    registry.register("DUPLICATE_CONTENT", DuplicateContentRule)
    registry.register("RESOURCE_REFERENCING", ResourceReferencingRule)
    registry.register("REAL_WORLD_USAGE", RealWorldUsageRule)
    registry.register("DEPENDENCY_CLARITY", DependencyClarityRule)
    registry.register("ERROR_HANDLING", ErrorHandlingRule)

    if llm_service:
        class LLMAssistedRuleWithService(LLMAssistedRule):
            def __init__(self, config):
                super().__init__(config, llm_service)

        registry.register("DESCRIPTION_CLARITY", LLMAssistedRuleWithService)
        registry.register("TRIGGER_CONDITIONS", LLMAssistedRuleWithService)
        registry.register("DESCRIPTION_ACCURACY", LLMAssistedRuleWithService)
        registry.register("CONCISENESS", LLMAssistedRuleWithService)
        registry.register("PROGRESSIVE_DISCLOSURE", LLMAssistedRuleWithService)
        registry.register("IMPERATIVE_STYLE", LLMAssistedRuleWithService)
        registry.register("RESOURCES_NECESSITY", LLMAssistedRuleWithService)
        registry.register("UTILITY_SCORE", LLMAssistedRuleWithService)
        registry.register("CODE_QUALITY", LLMAssistedRuleWithService)


__all__ = [
    "BaseRule",
    "RuleResult",
    "RuleRegistry",
    "SkillMdExistsRule",
    "YamlValidRule",
    "DirectoryStructureRule",
    "ContentLengthRule",
    "LLMAssistedRule",
    "DuplicateContentRule",
    "ResourceReferencingRule",
    "RealWorldUsageRule",
    "DependencyClarityRule",
    "ErrorHandlingRule",
    "register_default_rules"
]
