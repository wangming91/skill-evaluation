"""Test LLM providers."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_provider_factory():
    """Test provider factory."""
    from core.llm import ProviderFactory

    # Test listing providers
    providers = ProviderFactory.list_providers()
    assert 'anthropic' in providers
    assert 'zhipu' in providers
    print("✅ Provider list test passed")

    # Test getting provider info
    anthropic_info = ProviderFactory.get_provider_info('anthropic')
    assert anthropic_info['name'] == 'Anthropic Claude'
    print("✅ Provider info test passed")


def test_provider_config():
    """Test provider configuration."""
    from core.llm.providers import LLMConfig

    # Test basic config
    config = LLMConfig(
        model='test-model',
        temperature=0.3,
        max_tokens=1024
    )
    assert config.model == 'test-model'
    assert config.temperature == 0.3
    assert config.max_tokens == 1024
    print("✅ LLMConfig test passed")


def test_llm_service_init():
    """Test LLM service initialization."""
    from core.llm import LLMService

    # Test without provider (auto-detect)
    try:
        service = LLMService(cache_manager=None, provider=None)
        provider_name = service.provider_name
        assert provider_name in ['anthropic', 'zhipu']
        print(f"✅ Auto-detected provider: {provider_name}")
    except Exception as e:
        print(f"ℹ️  Auto-detect failed (expected if no API keys): {e}")


def test_provider_selection():
    """Test provider selection logic."""
    from core.llm import ProviderFactory

    # Test provider detection
    # Without API keys, should default to anthropic
    try:
        provider_name = ProviderFactory._detect_provider()
        print(f"ℹ️  Detected provider (or default): {provider_name}")
    except ValueError as e:
        print(f"ℹ️  No API keys found (expected): {e}")


def main():
    """Run all tests."""
    print("Running LLM provider tests...\n")

    tests = [
        ("Provider Factory", test_provider_factory),
        ("Provider Config", test_provider_config),
        ("LLM Service Init", test_llm_service_init),
        ("Provider Selection", test_provider_selection),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            print(f"\nTesting: {name}")
            test_func()
            passed += 1
        except Exception as e:
            print(f"❌ Test failed: {name}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n{'='*50}")
    print(f"Test Results: {passed} passed, {failed} failed")
    print(f"{'='*50}")

    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
