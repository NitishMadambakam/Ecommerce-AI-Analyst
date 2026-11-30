import os

from dotenv import load_dotenv


load_dotenv()


def test_llm_credentials():

    print("\n===== LLM CREDENTIALS TEST =====\n")

    # ==========================================
    # TEST 1: LLM PROVIDER
    # ==========================================

    provider = os.getenv("LLM_PROVIDER")

    assert provider == "gemini", (
        "Invalid or missing LLM provider."
    )

    print(f"LLM Provider: {provider}")
    print("Provider Configuration: PASS")

    # ==========================================
    # TEST 2: API KEY
    # ==========================================

    api_key = os.getenv("GEMINI_API_KEY")

    assert api_key and api_key.strip(), (
        "Google API key is missing."
    )

    assert api_key != "your_actual_gemini_api_key", (
        "Replace the placeholder with your actual API key."
    )

    print("\nAPI Key: Configured (Hidden)")
    print("API Key Configuration: PASS")

    # ==========================================
    # TEST 3: TEMPERATURE
    # ==========================================

    temperature = float(
        os.getenv("LLM_TEMPERATURE", 0)
    )

    assert 0 <= temperature <= 1

    print(f"\nTemperature: {temperature}")
    print("Temperature Configuration: PASS")

    # ==========================================
    # TEST 4: TIMEOUT
    # ==========================================

    timeout = int(
        os.getenv("LLM_TIMEOUT_SECONDS", 60)
    )

    assert timeout > 0

    print(f"\nTimeout: {timeout} seconds")
    print("Timeout Configuration: PASS")

    # ==========================================
    # TEST 5: RETRIES
    # ==========================================

    max_retries = int(
        os.getenv("LLM_MAX_RETRIES", 2)
    )

    assert max_retries >= 0

    print(f"\nMaximum Retries: {max_retries}")
    print("Retry Configuration: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_credentials()