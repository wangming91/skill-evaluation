"""Factory for creating LLM provider instances."""
import os
from typing import Optional
from .base_provider import BaseLLMProvider, LLMConfig
from .anthropic_provider import AnthropicProvider
from .zhipu_provider import ZhipuProvider


# Registry of available providers
PROVIDER_REGISTRY = {
    'anthropic': {
        'class': AnthropicProvider,
        'env_key': 'ANTHROPIC_API_KEY',
        'default_model': 'claude-3-5-sonnet-20241022',
        'name': 'Anthropic Claude'
    },
    'zhipu': {
        'class': ZhipuProvider,
        'env_key': 'ZHIPU_API_KEY',
        'default_model': 'glm-4',
        'name': 'Zhipu AI (智谱AI)'
    }
}


class ProviderFactory:
    """Factory for creating LLM provider instances."""

    @staticmethod
    def get_available_providers() -> dict:
        """Get list of available providers.

        Returns:
            Dict mapping provider names to their metadata
        """
        return PROVIDER_REGISTRY

    @staticmethod
    def list_providers() -> list:
        """List available provider names.

        Returns:
            List of provider names
        """
        return list(PROVIDER_REGISTRY.keys())

    @staticmethod
    def create(provider_name: str, config: Optional[LLMConfig] = None,
              **kwargs) -> BaseLLMProvider:
        """Create an LLM provider instance.

        Args:
            provider_name: Name of the provider (anthropic, zhipu)
            config: Optional LLMConfig object
            **kwargs: Additional configuration parameters

        Returns:
            Provider instance

        Raises:
            ValueError: If provider name is invalid or configuration is missing

        Example:
            >>> provider = ProviderFactory.create('anthropic',
            ...                                  api_key='sk-xxx',
            ...                                  model='claude-3-5-sonnet-20241022')
            >>> provider = ProviderFactory.create('zhipu',
            ...                                  api_key='xxx',
            ...                                  model='glm-4')
        """
        # Normalize provider name
        provider_name = provider_name.lower().strip()

        # Check if provider exists
        if provider_name not in PROVIDER_REGISTRY:
            available = ', '.join(PROVIDER_REGISTRY.keys())
            raise ValueError(
                f"Unknown provider: {provider_name}. "
                f"Available providers: {available}"
            )

        provider_info = PROVIDER_REGISTRY[provider_name]

        # Build configuration
        if config is None:
            config = ProviderFactory._build_config(provider_name, **kwargs)

        # Create provider instance
        provider_class = provider_info['class']
        return provider_class(config)

    @staticmethod
    def create_from_env(provider_name: Optional[str] = None,
                      **kwargs) -> BaseLLMProvider:
        """Create provider from environment variables.

        Args:
            provider_name: Name of provider (if None, auto-detect)
            **kwargs: Additional configuration to override env vars

        Returns:
            Provider instance

        Raises:
            ValueError: If no API key is found in environment
        """
        # Auto-detect provider if not specified
        if provider_name is None:
            provider_name = ProviderFactory._detect_provider()

        # Build config from environment
        config = ProviderFactory._build_config_from_env(provider_name, **kwargs)

        return ProviderFactory.create(provider_name, config)

    @staticmethod
    def _detect_provider() -> str:
        """Detect which provider to use based on environment variables.

        Returns:
            Provider name

        Raises:
            ValueError: If no API key is found
        """
        for provider_name, info in PROVIDER_REGISTRY.items():
            env_key = info['env_key']
            if os.getenv(env_key):
                return provider_name

        raise ValueError(
            "No LLM API key found in environment. "
            "Set one of the following:\n" +
            "\n".join(
                f"  - {info['env_key']}"
                for info in PROVIDER_REGISTRY.values()
            )
        )

    @staticmethod
    def _build_config(provider_name: str, **kwargs) -> LLMConfig:
        """Build LLMConfig from parameters.

        Args:
            provider_name: Name of provider
            **kwargs: Configuration parameters

        Returns:
            LLMConfig instance
        """
        provider_info = PROVIDER_REGISTRY[provider_name]

        # Extract or get defaults
        api_key = kwargs.get('api_key')
        model = kwargs.get('model', provider_info['default_model'])
        temperature = kwargs.get('temperature', 0.3)
        max_tokens = kwargs.get('max_tokens', 1024)
        base_url = kwargs.get('base_url')
        timeout = kwargs.get('timeout', 60)
        max_retries = kwargs.get('max_retries', 3)
        retry_delay = kwargs.get('retry_delay', 1.0)
        max_retry_delay = kwargs.get('max_retry_delay', 10.0)
        retry_backoff = kwargs.get('retry_backoff', 2.0)

        # Validate API key
        if not api_key:
            env_key = provider_info['env_key']
            api_key = os.getenv(env_key)
            if not api_key:
                raise ValueError(
                    f"API key is required. "
                    f"Set {env_key} environment variable or pass api_key parameter."
                )

        return LLMConfig(
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            retry_delay=retry_delay,
            max_retry_delay=max_retry_delay,
            retry_backoff=retry_backoff
        )

    @staticmethod
    def _build_config_from_env(provider_name: str, **kwargs) -> LLMConfig:
        """Build LLMConfig from environment variables with overrides.

        Args:
            provider_name: Name of provider
            **kwargs: Configuration to override env vars

        Returns:
            LLMConfig instance
        """
        provider_info = PROVIDER_REGISTRY[provider_name]

        # Get config from env
        config_data = {
            'api_key': os.getenv(provider_info['env_key']),
            'model': os.getenv(f'{provider_name.upper()}_MODEL',
                              provider_info['default_model']),
            'temperature': float(os.getenv('LLM_TEMPERATURE', '0.3')),
            'max_tokens': int(os.getenv('LLM_MAX_TOKENS', '1024')),
            'base_url': os.getenv(f'{provider_name.upper()}_BASE_URL'),
            'timeout': int(os.getenv('LLM_TIMEOUT', '60')),
            'max_retries': int(os.getenv('LLM_MAX_RETRIES', '3')),
            'retry_delay': float(os.getenv('LLM_RETRY_DELAY', '1.0')),
            'max_retry_delay': float(os.getenv('LLM_MAX_RETRY_DELAY', '10.0')),
            'retry_backoff': float(os.getenv('LLM_RETRY_BACKOFF', '2.0'))
        }

        # Apply overrides
        config_data.update(kwargs)

        return LLMConfig(**config_data)

    @staticmethod
    def get_provider_info(provider_name: str) -> dict:
        """Get information about a provider.

        Args:
            provider_name: Name of provider

        Returns:
            Dict with provider metadata

        Raises:
            ValueError: If provider name is invalid
        """
        provider_name = provider_name.lower().strip()

        if provider_name not in PROVIDER_REGISTRY:
            raise ValueError(f"Unknown provider: {provider_name}")

        info = PROVIDER_REGISTRY[provider_name].copy()
        info['provider'] = provider_name

        return info


# Convenience function
def create_provider(provider_name: str, config: Optional[LLMConfig] = None,
                   **kwargs) -> BaseLLMProvider:
    """Create an LLM provider (convenience function).

    Args:
        provider_name: Name of provider
        config: Optional LLMConfig
        **kwargs: Additional configuration

    Returns:
        Provider instance
    """
    return ProviderFactory.create(provider_name, config, **kwargs)
