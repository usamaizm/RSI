import pytest

from rsi.providers import CallableProvider, GenerationRequest, ProviderRegistry


def test_local_callable_provider_returns_attributed_response():
    provider = CallableProvider(
        lambda request: request.prompt.upper(),
        name="local-test",
        model="tiny-test-model",
    )
    response = provider.generate(GenerationRequest("hello"))

    assert response.text == "HELLO"
    assert response.provider == "local-test"
    assert response.model == "tiny-test-model"
    assert response.metadata["execution"] == "local"


def test_request_rejects_empty_prompt():
    with pytest.raises(ValueError, match="non-empty"):
        GenerationRequest("  ")


def test_callable_provider_rejects_non_text_output():
    provider = CallableProvider(lambda _: 42)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="return a string"):
        provider.generate(GenerationRequest("hello"))


def test_registry_requires_explicit_unique_names():
    registry = ProviderRegistry()
    first = CallableProvider(lambda _: "one", name="local")
    second = CallableProvider(lambda _: "two", name="local")
    registry.register(first)

    assert registry.names() == ("local",)
    assert registry.get("local") is first
    with pytest.raises(ValueError, match="already registered"):
        registry.register(second)
    registry.register(second, replace=True)
    assert registry.get("local") is second


def test_registry_reports_unknown_provider():
    with pytest.raises(KeyError, match="unknown provider"):
        ProviderRegistry().get("missing")
