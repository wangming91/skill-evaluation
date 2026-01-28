"""Anthropic Claude provider implementation."""
import anthropic
import time
from typing import Dict, Any
from .base_provider import BaseLLMProvider, LLMConfig, LLMUsage


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude LLM provider.

    Supports Claude 3.5 Sonnet and other Claude models.
    """

    # Model pricing (per 1K tokens in USD)
    COST_PER_1K = {
        'claude-3-5-sonnet-20241022': {
            'input': 0.003,
            'output': 0.015
        },
        'claude-3-opus-20240229': {
            'input': 0.015,
            'output': 0.075
        },
        'claude-3-sonnet-20240229': {
            'input': 0.003,
            'output': 0.015
        },
        'claude-3-haiku-20240307': {
            'input': 0.00025,
            'output': 0.00125
        }
    }

    # Model capabilities
    MODEL_INFO = {
        'claude-3-5-sonnet-20241022': {
            'max_input_tokens': 200000,
            'max_output_tokens': 8192
        },
        'claude-3-opus-20240229': {
            'max_input_tokens': 200000,
            'max_output_tokens': 4096
        },
        'claude-3-sonnet-20240229': {
            'max_input_tokens': 200000,
            'max_output_tokens': 4096
        },
        'claude-3-haiku-20240307': {
            'max_input_tokens': 200000,
            'max_output_tokens': 4096
        }
    }

    def __init__(self, config: LLMConfig):
        """Initialize Anthropic provider.

        Args:
            config: Configuration including API key and model
        """
        super().__init__(config)
        self._initialize_client()

    def _validate_config(self):
        """Validate Anthropic configuration.

        Raises:
            ValueError: If API key or model is missing/invalid
        """
        if not self.config.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")

        if not self.config.model:
            raise ValueError("Model name is required")

        if self.config.model not in self.COST_PER_1K:
            available = ', '.join(self.COST_PER_1K.keys())
            raise ValueError(
                f"Unknown model: {self.config.model}. "
                f"Available models: {available}"
            )

    def _initialize_client(self):
        """Initialize Anthropic client."""
        self.client = anthropic.Anthropic(api_key=self.config.api_key)

    def call_api(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Call Anthropic Claude API.

        Args:
            prompt: The prompt to send
            **kwargs: Additional parameters (max_tokens, temperature, etc.)

        Returns:
            Dict with content and usage info

        Raises:
            Exception: If API call fails after retries
        """
        max_tokens = kwargs.get('max_tokens', self.config.max_tokens)
        temperature = kwargs.get('temperature', self.config.temperature)

        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                response = self.client.messages.create(
                    model=self.config.model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                # Parse response
                content = response.content[0].text
                parsed = self.parse_response(content)

                # Extract usage info
                if hasattr(response, 'usage'):
                    input_tokens = response.usage.input_tokens
                    output_tokens = response.usage.output_tokens
                    total_tokens = input_tokens + output_tokens
                    cost = self.calculate_cost(input_tokens, output_tokens)

                    usage = LLMUsage(
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        total_tokens=total_tokens,
                        cost=cost
                    )

                    parsed['usage'] = usage.to_dict()

                return parsed

            except (anthropic.APIConnectionError,
                   anthropic.APITimeoutError,
                   anthropic.RateLimitError) as e:
                last_error = e

                if attempt < self.config.max_retries - 1:
                    delay = min(
                        self.config.retry_delay * (self.config.retry_backoff ** attempt),
                        self.config.max_retry_delay
                    )
                    print(f"Anthropic API error (attempt {attempt + 1}/{self.config.max_retries}): {e}")
                    print(f"Retrying in {delay:.1f} seconds...")
                    time.sleep(delay)
                else:
                    print(f"Failed after {self.config.max_retries} attempts: {e}")
                    break

            except Exception as e:
                last_error = e
                print(f"Unexpected error: {e}")
                break

        # Return error result
        error_result = {
            "score": 0,
            "reasons": [f"Anthropic API error: {str(last_error)}"] if last_error else ["Unknown error"],
            "suggestions": ["Check API key and connectivity", "Try again later"],
            "error": str(last_error) if last_error else "Unknown",
            "failed": True,
            "usage": {
                'input_tokens': 0,
                'output_tokens': 0,
                'total_tokens': 0,
                'cost': 0.0
            }
        }

        return error_result

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for Anthropic API.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD
        """
        model_costs = self.COST_PER_1K.get(self.config.model, {})
        input_cost = (input_tokens / 1000) * model_costs.get('input', 0.0)
        output_cost = (output_tokens / 1000) * model_costs.get('output', 0.0)
        return input_cost + output_cost

    def get_model_info(self) -> Dict[str, Any]:
        """Get Anthropic model information.

        Returns:
            Dict with model details
        """
        return {
            'name': self.config.model,
            'provider': 'anthropic',
            'provider_name': 'Anthropic Claude',
            'max_input_tokens': self.MODEL_INFO.get(
                self.config.model, {}
            ).get('max_input_tokens', 0),
            'max_output_tokens': self.MODEL_INFO.get(
                self.config.model, {}
            ).get('max_output_tokens', 0),
            'cost_per_1k': self.COST_PER_1K.get(self.config.model, {}),
            'temperature': self.config.temperature,
            'max_tokens': self.config.max_tokens
        }
