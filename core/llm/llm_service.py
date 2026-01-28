"""LLM service with multi-provider support."""
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass, field

from .providers import BaseLLMProvider, ProviderFactory
from .providers.base_provider import LLMConfig


@dataclass
class UsageStats:
    """Track LLM usage and costs across all providers."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    retry_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_calls': self.total_calls,
            'successful_calls': self.successful_calls,
            'failed_calls': self.failed_calls,
            'success_rate': (self.successful_calls / self.total_calls * 100) if self.total_calls > 0 else 0,
            'total_tokens': self.total_tokens,
            'total_cost': self.total_cost,
            'retry_count': self.retry_count
        }


class LLMService:
    """LLM service with multi-provider support.

    Supports multiple LLM providers including:
    - Anthropic Claude
    - Zhipu AI (智谱AI)

    Provider can be specified via:
    1. Environment variable: LLM_PROVIDER
    2. Provider-specific API key (auto-detection)
    3. Explicit provider name
    """

    def __init__(self, cache_manager=None, provider: Optional[str] = None,
                 **config_kwargs):
        """Initialize LLM service.

        Args:
            cache_manager: Cache manager instance for caching responses
            provider: Provider name (anthropic, zhipu). If None, auto-detect.
            **config_kwargs: Additional configuration parameters

        Raises:
            ValueError: If no provider can be initialized
        """
        self.cache = cache_manager
        self.usage_stats = UsageStats()

        # Determine provider
        self.provider_name = self._determine_provider(provider)

        # Create provider
        self.provider = self._create_provider(self.provider_name, **config_kwargs)

        # Cost control
        self.max_monthly_cost = float(os.getenv("LLM_MAX_MONTHLY_COST", "50.0"))
        self.current_monthly_cost = 0.0

    def _determine_provider(self, provider: Optional[str]) -> str:
        """Determine which provider to use.

        Priority:
        1. Explicit provider parameter
        2. LLM_PROVIDER environment variable
        3. Auto-detect from available API keys

        Args:
            provider: Explicit provider name

        Returns:
            Provider name
        """
        if provider:
            return provider.lower()

        # Check environment variable
        env_provider = os.getenv("LLM_PROVIDER")
        if env_provider:
            return env_provider.lower()

        # Auto-detect
        try:
            return ProviderFactory._detect_provider()
        except ValueError:
            # Fall back to default
            print("WARNING: No LLM API key found. Defaulting to Anthropic provider.")
            print("Set ANTHROPIC_API_KEY or ZHIPU_API_KEY environment variable.")
            return "anthropic"

    def _create_provider(self, provider_name: str, **kwargs) -> BaseLLMProvider:
        """Create provider instance.

        Args:
            provider_name: Name of provider
            **kwargs: Additional configuration

        Returns:
            Provider instance

        Raises:
            ValueError: If provider cannot be created
        """
        try:
            return ProviderFactory.create_from_env(provider_name, **kwargs)
        except ValueError as e:
            raise ValueError(
                f"Failed to initialize LLM provider '{provider_name}': {e}"
            )

    def check_cost_limit(self) -> bool:
        """Check if monthly cost limit has been reached.

        Returns:
            True if under limit, False otherwise
        """
        if self.current_monthly_cost >= self.max_monthly_cost:
            print(f"ERROR: Monthly LLM cost limit reached: ${self.current_monthly_cost:.2f}")
            return False

        warning_threshold = float(self.max_monthly_cost) * 0.8
        if self.current_monthly_cost >= warning_threshold:
            remaining = float(self.max_monthly_cost) - self.current_monthly_cost
            print(f"WARNING: Approaching cost limit. ${remaining:.2f} remaining this month")

        return True

    def get_usage_report(self) -> Dict[str, Any]:
        """Get usage statistics.

        Returns:
            Dict with usage statistics
        """
        stats = self.usage_stats.to_dict()
        stats['current_monthly_cost'] = self.current_monthly_cost
        stats['provider'] = self.provider_name
        stats['model_info'] = self.provider.get_model_info()

        return stats

    def evaluate(self, prompt: str, skill_context: Dict[str, Any],
                 use_cache: bool = True, **kwargs) -> Dict[str, Any]:
        """Evaluate a prompt using LLM.

        Args:
            prompt: The prompt to send to LLM
            skill_context: Context information (name, description, etc.)
            use_cache: Whether to use caching
            **kwargs: Additional provider-specific parameters

        Returns:
            Dict containing evaluation result
        """
        # Check cost limit
        if not self.check_cost_limit():
            return {
                "score": 0,
                "reasons": ["Monthly cost limit reached"],
                "suggestions": ["Contact administrator or reset monthly cost"],
                "cost_limited": True,
                "failed": True
            }

        # Call provider
        try:
            self.usage_stats.total_calls += 1

            result = self.provider.evaluate(
                prompt=prompt,
                use_cache=use_cache,
                cache_manager=self.cache,
                **kwargs
            )

            # Update stats
            if not result.get('failed', False):
                self.usage_stats.successful_calls += 1

                if 'usage' in result:
                    usage = result['usage']
                    self.usage_stats.total_tokens += usage.get('total_tokens', 0)
                    self.usage_stats.total_cost += usage.get('cost', 0.0)
                    self.current_monthly_cost += usage.get('cost', 0.0)
            else:
                self.usage_stats.failed_calls += 1

            return result

        except Exception as e:
            self.usage_stats.failed_calls += 1
            print(f"LLM evaluation error: {e}")

            return {
                "score": 0,
                "reasons": [f"LLM evaluation failed: {str(e)}"],
                "suggestions": ["Check LLM configuration and connectivity", "Try again later"],
                "error": str(e),
                "failed": True
            }

    def get_provider_info(self) -> Dict[str, Any]:
        """Get information about current provider.

        Returns:
            Dict with provider details
        """
        return self.provider.get_model_info()

    def switch_provider(self, provider_name: str, **config_kwargs):
        """Switch to a different LLM provider.

        Args:
            provider_name: Name of new provider
            **config_kwargs: New configuration

        Raises:
            ValueError: If provider cannot be created
        """
        print(f"Switching from {self.provider_name} to {provider_name}...")
        self.provider_name = provider_name.lower()
        self.provider = self._create_provider(self.provider_name, **config_kwargs)
        print(f"Successfully switched to {self.provider_name}")
