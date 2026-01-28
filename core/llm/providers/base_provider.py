"""Base class for all LLM providers."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class LLMUsage:
    """Track LLM usage statistics."""
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            'input_tokens': self.input_tokens,
            'output_tokens': self.output_tokens,
            'total_tokens': self.total_tokens,
            'cost': self.cost
        }


@dataclass
class LLMConfig:
    """Configuration for LLM provider."""
    model: str
    temperature: float
    max_tokens: int
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    timeout: int = 60
    max_retries: int = 3
    retry_delay: float = 1.0
    max_retry_delay: float = 10.0
    retry_backoff: float = 2.0


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers.

    All LLM providers must implement this interface to ensure
    consistency across different AI services.
    """

    def __init__(self, config: LLMConfig):
        """Initialize the LLM provider.

        Args:
            config: Configuration for the provider
        """
        self.config = config
        self._validate_config()

    @abstractmethod
    def _validate_config(self):
        """Validate provider-specific configuration.

        Raises:
            ValueError: If configuration is invalid
        """
        pass

    @abstractmethod
    def _initialize_client(self):
        """Initialize the provider's API client.

        This method should set up any necessary connections,
        authentication, or client objects.
        """
        pass

    @abstractmethod
    def call_api(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Call the LLM API.

        Args:
            prompt: The prompt to send to the LLM
            **kwargs: Additional provider-specific parameters

        Returns:
            Dict containing:
                - content: The generated text
                - usage: LLMUsage object with token counts and cost

        Raises:
            Exception: If API call fails
        """
        pass

    @abstractmethod
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for a given number of tokens.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD
        """
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the model.

        Returns:
            Dict containing:
                - name: Model name
                - provider: Provider name
                - max_input_tokens: Maximum input tokens
                - max_output_tokens: Maximum output tokens
                - cost_per_1k: Dict with input/output costs
        """
        pass

    def evaluate(self, prompt: str, use_cache: bool = True,
                 cache_manager=None, **kwargs) -> Dict[str, Any]:
        """Evaluate a prompt with caching support.

        Args:
            prompt: The prompt to evaluate
            use_cache: Whether to use caching
            cache_manager: Cache manager instance
            **kwargs: Additional parameters

        Returns:
            Dict containing evaluation result with usage info
        """
        cache_key = self._generate_cache_key(prompt, kwargs)

        if use_cache and cache_manager:
            cached = cache_manager.get(f"llm:{cache_key}")
            if cached:
                return cached

        # Call API
        result = self.call_api(prompt, **kwargs)

        # Cache result
        if use_cache and cache_manager:
            cache_manager.set(f"llm:{cache_key}", result)

        return result

    def _generate_cache_key(self, prompt: str, context: Dict) -> str:
        """Generate a cache key for the request.

        Args:
            prompt: The prompt text
            context: Additional context dictionary

        Returns:
            MD5 hash of the request
        """
        import hashlib
        import json

        # Extract stable fields from context
        stable_context = {
            k: v for k, v in context.items()
            if k in ['name', 'description']
        }

        cache_str = f"{prompt}:{json.dumps(stable_context, sort_keys=True)}"
        return hashlib.md5(cache_str.encode()).hexdigest()

    def parse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response into structured format.

        Args:
            response_text: Raw response text from LLM

        Returns:
            Parsed dictionary
        """
        import json
        import re

        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text
            json_match = re.search(r'\{[^{}]*\}', response_text)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass

            # Return default structure
            return {
                "score": 50,
                "reasons": ["Failed to parse LLM response"],
                "suggestions": ["Manual review required"]
            }
