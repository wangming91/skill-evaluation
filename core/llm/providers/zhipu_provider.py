"""Zhipu AI (GLM) provider implementation."""
import time
from typing import Dict, Any
from .base_provider import BaseLLMProvider, LLMConfig, LLMUsage


class ZhipuProvider(BaseLLMProvider):
    """Zhipu AI GLM LLM provider.

    Supports GLM-4 series models including GLM-4, GLM-4-Flash, GLM-4-Air, etc.
    """

    # Model pricing (per 1K tokens in RMB, converted to USD approx)
    # Exchange rate: 1 RMB ≈ 0.14 USD
    COST_PER_1K = {
        'glm-4': {
            'input': 0.01,  # 0.01 RMB ≈ 0.0014 USD
            'output': 0.01  # 0.01 RMB ≈ 0.0014 USD
        },
        'glm-4-flash': {
            'input': 0.0001,  # 0.0001 RMB ≈ 0.000014 USD
            'output': 0.0001  # 0.000014 USD
        },
        'glm-4-air': {
            'input': 0.001,  # 0.001 RMB ≈ 0.00014 USD
            'output': 0.001  # 0.00014 USD
        },
        'glm-4-plus': {
            'input': 0.05,  # 0.05 RMB ≈ 0.007 USD
            'output': 0.05  # 0.007 USD
        },
        'glm-4-long': {
            'input': 0.0005,  # 0.0005 RMB ≈ 0.00007 USD
            'output': 0.0005  # 0.00007 USD
        }
    }

    # Model capabilities
    MODEL_INFO = {
        'glm-4': {
            'max_input_tokens': 128000,
            'max_output_tokens': 8192
        },
        'glm-4-flash': {
            'max_input_tokens': 128000,
            'max_output_tokens': 4096
        },
        'glm-4-air': {
            'max_input_tokens': 128000,
            'max_output_tokens': 4096
        },
        'glm-4-plus': {
            'max_input_tokens': 128000,
            'max_output_tokens': 8192
        },
        'glm-4-long': {
            'max_input_tokens': 1000000,
            'max_output_tokens': 4096
        }
    }

    def __init__(self, config: LLMConfig):
        """Initialize Zhipu AI provider.

        Args:
            config: Configuration including API key and model
        """
        super().__init__(config)
        self._initialize_client()

    def _validate_config(self):
        """Validate Zhipu AI configuration.

        Raises:
            ValueError: If API key or model is missing/invalid
        """
        if not self.config.api_key:
            raise ValueError("ZHIPU_API_KEY is required")

        if not self.config.model:
            raise ValueError("Model name is required")

        if self.config.model not in self.COST_PER_1K:
            available = ', '.join(self.COST_PER_1K.keys())
            raise ValueError(
                f"Unknown model: {self.config.model}. "
                f"Available models: {available}"
            )

    def _initialize_client(self):
        """Initialize Zhipu AI client.

        Zhipu AI uses OpenAI-compatible API, so we can use OpenAI client.
        """
        try:
            from openai import OpenAI
            base_url = self.config.base_url or "https://open.bigmodel.cn/api/paas/v4"
            self.client = OpenAI(
                api_key=self.config.api_key,
                base_url=base_url,
                timeout=self.config.timeout
            )
        except ImportError:
            raise ImportError(
                "openai package is required for Zhipu AI provider. "
                "Install it with: pip install openai"
            )

    def call_api(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Call Zhipu AI API.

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
                response = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature
                )

                # Parse response
                content = response.choices[0].message.content
                parsed = self.parse_response(content)

                # Extract usage info
                if hasattr(response, 'usage'):
                    input_tokens = response.usage.prompt_tokens
                    output_tokens = response.usage.completion_tokens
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

            except Exception as e:
                last_error = e

                # Check if it's a retryable error
                retryable_errors = [
                    'timeout',
                    'rate limit',
                    'connection',
                    'service unavailable'
                ]

                is_retryable = any(
                    err in str(e).lower()
                    for err in retryable_errors
                )

                if is_retryable and attempt < self.config.max_retries - 1:
                    delay = min(
                        self.config.retry_delay * (self.config.retry_backoff ** attempt),
                        self.config.max_retry_delay
                    )
                    print(f"Zhipu AI API error (attempt {attempt + 1}/{self.config.max_retries}): {e}")
                    print(f"Retrying in {delay:.1f} seconds...")
                    time.sleep(delay)
                else:
                    print(f"Failed after {self.config.max_retries} attempts: {e}")
                    break

        # Return error result
        error_result = {
            "score": 0,
            "reasons": [f"Zhipu AI API error: {str(last_error)}"] if last_error else ["Unknown error"],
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
        """Calculate cost for Zhipu AI API.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD (converted from RMB)
        """
        model_costs = self.COST_PER_1K.get(self.config.model, {})

        # Prices are in RMB, convert to USD (1 RMB ≈ 0.14 USD)
        rmb_to_usd_rate = 0.14

        input_cost_rmb = (input_tokens / 1000) * model_costs.get('input', 0.0)
        output_cost_rmb = (output_tokens / 1000) * model_costs.get('output', 0.0)

        total_cost_usd = (input_cost_rmb + output_cost_rmb) * rmb_to_usd_rate

        return total_cost_usd

    def get_model_info(self) -> Dict[str, Any]:
        """Get Zhipu AI model information.

        Returns:
            Dict with model details
        """
        return {
            'name': self.config.model,
            'provider': 'zhipu',
            'provider_name': 'Zhipu AI (智谱AI)',
            'max_input_tokens': self.MODEL_INFO.get(
                self.config.model, {}
            ).get('max_input_tokens', 0),
            'max_output_tokens': self.MODEL_INFO.get(
                self.config.model, {}
            ).get('max_output_tokens', 0),
            'cost_per_1k': self.COST_PER_1K.get(self.config.model, {}),
            'currency': 'USD (converted from RMB)',
            'temperature': self.config.temperature,
            'max_tokens': self.config.max_tokens
        }
