import pytest

from pydantic import ValidationError

from core.llm_config import (
    LLMConfig,
    get_llm_config
)


def test_llm_config():

    print("\n===== LLM CONFIGURATION TEST =====\n")

    config = get_llm_config()

    # ==========================================
    # TEST 1: CONFIGURATION LOADING
    # ==========================================

    assert isinstance(config, LLMConfig)

    print("Configuration Loading: PASS")

    # ==========================================
    # TEST 2: PROVIDER AND MODEL
    # ==========================================

    assert config.llm_provider == "gemini"
    assert config.llm_model.startswith("gemini-")

    print("Provider and Model: PASS")

    # ==========================================
    # TEST 3: API KEY SECURITY
    # ==========================================

    api_key = config.gemini_api_key.get_secret_value()

    assert api_key
    assert api_key not in str(config)
    assert api_key not in str(config.get_summary())

    print("API Key Security: PASS")

    # ==========================================
    # TEST 4: GENERATION SETTINGS
    # ==========================================

    assert 0 <= config.llm_temperature <= 1
    assert config.llm_timeout_seconds > 0
    assert config.llm_max_retries >= 0

    print("Generation Configuration: PASS")

    # ==========================================
    # TEST 5: RATE LIMIT SETTINGS
    # ==========================================

    assert config.llm_rpm > 0
    assert config.llm_tpm > 0
    assert config.llm_rpd > 0

    print("Rate Limit Configuration: PASS")

    # ==========================================
    # TEST 6: CONFIGURATION CACHING
    # ==========================================

    config_2 = get_llm_config()

    assert config is config_2

    print("Configuration Caching: PASS")

    # ==========================================
    # TEST 7: INVALID CONFIGURATION
    # ==========================================

    with pytest.raises(ValidationError):

        LLMConfig(llm_temperature=-1)

    with pytest.raises(ValidationError):

        LLMConfig(llm_rpm=0)

    with pytest.raises(ValidationError):

        LLMConfig(gemini_api_key="")

    with pytest.raises(ValidationError):

        LLMConfig(llm_model="invalid-model")

    print("Invalid Configuration Rejection: PASS")

    # ==========================================
    # TEST 8: IMMUTABLE CONFIGURATION
    # ==========================================

    with pytest.raises(ValidationError):

        config.llm_temperature = 0.5

    print("Configuration Immutability: PASS")

    # ==========================================
    # DISPLAY SAFE SUMMARY
    # ==========================================

    print("\n===== CONFIGURATION SUMMARY =====\n")

    for key, value in config.get_summary().items():

        print(f"{key}: {value}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_config()