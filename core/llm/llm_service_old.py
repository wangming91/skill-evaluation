"""LLM service for assisted evaluation with retry and cost control."""
import anthropic
import hashlib
import json
from typing import Dict, Any, Optional
import os
import time
from dataclasses import dataclass, field


@dataclass
class UsageStats:
    """Track LLM usage and costs."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    retry_count: int = 0


class LLMService:
    """LLM service for assisted evaluation with caching."""

    def __init__(self, cache_manager):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")

        self.client = anthropic.Anthropic(api_key=api_key)
        self.cache = cache_manager
        self.model = "claude-3-5-sonnet-20241022"
        self.temperature = 0.3

        self.retry_config = {
            'max_retries': 3,
            'initial_delay': 1.0,
            'max_delay': 10.0,
            'exponential_base': 2.0
        }

        self.usage_stats = UsageStats()

        self.cost_per_1k_tokens = {
            'claude-3-5-sonnet-20241022': {
                'input': 0.003,
                'output': 0.015
            }
        }

        self.max_monthly_cost = float(os.getenv("LLM_MAX_MONTHLY_COST", "50.0"))
        self.current_monthly_cost = 0.0

    def check_cost_limit(self) -> bool:
        if self.current_monthly_cost >= self.max_monthly_cost:
            print(f"ERROR: Monthly LLM cost limit reached: ${self.current_monthly_cost:.2f}")
            return False

        warning_threshold = float(self.max_monthly_cost) * 0.8
        if self.current_monthly_cost >= warning_threshold:
            remaining = float(self.max_monthly_cost) - self.current_monthly_cost
            print(f"WARNING: Approaching cost limit. ${remaining:.2f} remaining this month")

        return True

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        model_costs = self.cost_per_1k_tokens.get(self.model, {})
        input_cost = (input_tokens / 1000) * model_costs.get('input', 0.0)
        output_cost = (output_tokens / 1000) * model_costs.get('output', 0.0)
        return input_cost + output_cost

    def get_usage_report(self) -> Dict:
        return {
            'total_calls': self.usage_stats.total_calls,
            'successful_calls': self.usage_stats.successful_calls,
            'failed_calls': self.usage_stats.failed_calls,
            'success_rate': (self.usage_stats.successful_calls / self.usage_stats.total_calls * 100) if self.usage_stats.total_calls > 0 else 0,
            'total_tokens': self.usage_stats.total_tokens,
            'total_cost': self.usage_stats.total_cost,
            'current_monthly_cost': self.current_monthly_cost,
            'average_cost_per_call': (self.usage_stats.total_cost / self.usage_stats.total_calls) if self.usage_stats.total_calls > 0 else 0,
            'retry_count': self.usage_stats.retry_count
        }

    def evaluate(self, prompt: str, skill_context: Dict[str, Any], use_cache: bool = True) -> Dict[str, Any]:
        if not self.check_cost_limit():
            return {
                "score": 0,
                "reasons": ["Monthly cost limit reached"],
                "suggestions": ["Contact administrator or reset monthly cost"],
                "cost_limited": True
            }

        cache_key = self._generate_cache_key(prompt, skill_context)

        if use_cache:
            cached = self.cache.get(f"llm:{cache_key}")
            if cached:
                self.usage_stats.total_calls += 1
                self.usage_stats.successful_calls += 1
                return cached

        last_error = None
        for attempt in range(self.retry_config['max_retries']):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=1024,
                    temperature=self.temperature,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                self.usage_stats.total_calls += 1
                self.usage_stats.successful_calls += 1
                self.usage_stats.retry_count += attempt

                result = self._parse_response(response)

                if hasattr(response, 'usage'):
                    input_tokens = response.usage.input_tokens
                    output_tokens = response.usage.output_tokens
                    self.usage_stats.total_tokens += (input_tokens + output_tokens)
                    cost = self.calculate_cost(input_tokens, output_tokens)
                    self.usage_stats.total_cost += cost
                    self.current_monthly_cost += cost

                    if use_cache:
                        result['usage'] = {
                            'input_tokens': input_tokens,
                            'output_tokens': output_tokens,
                            'cost': cost
                        }

                if use_cache:
                    self.cache.set(f"llm:{cache_key}", result)

                return result

            except (anthropic.APIConnectionError,
                   anthropic.APITimeoutError,
                   anthropic.RateLimitError) as e:
                last_error = e
                self.usage_stats.failed_calls += 1

                if attempt < self.retry_config['max_retries'] - 1:
                    delay = self.retry_config['initial_delay'] * (
                        self.retry_config['exponential_base'] ** attempt
                    )
                    delay = min(delay, self.retry_config['max_delay'])
                    print(f"LLM API error (attempt {attempt + 1}/{self.retry_config['max_retries']}): {e}")
                    print(f"Retrying in {delay:.1f} seconds...")
                    time.sleep(delay)
                else:
                    print(f"Failed after {self.retry_config['max_retries']} attempts: {e}")
                    break

            except Exception as e:
                last_error = e
                self.usage_stats.failed_calls += 1
                print(f"Unexpected LLM error: {e}")
                break

        error_result = {
            "score": 0,
            "reasons": [f"LLM evaluation failed: {str(last_error)}" if last_error else "Unknown error"],
            "suggestions": ["Check LLM API key and connectivity", "Try again later"],
            "error": str(last_error) if last_error else "Unknown",
            "failed": True
        }

        if use_cache:
            error_result['usage'] = {
                'input_tokens': 0,
                'output_tokens': 0,
                'cost': 0.0
            }

        return error_result

    def _generate_cache_key(self, prompt: str, context: Dict) -> str:
        stable_context = {
            "name": context.get("name", ""),
            "description": context.get("description", "")
        }

        cache_str = f"{prompt}:{json.dumps(stable_context, sort_keys=True)}"
        return hashlib.md5(cache_str.encode()).hexdigest()

    def _parse_response(self, response) -> Dict:
        content = response.content[0].text
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return self._extract_json_from_text(content)

    def _extract_json_from_text(self, text: str) -> Dict:
        import re

        json_match = re.search(r'\{[^{}]*\}', text)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return {
            "score": 50,
            "reasons": ["Failed to parse LLM response"],
            "suggestions": ["Manual review required"]
        }
